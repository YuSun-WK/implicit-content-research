"""TriggerBench adapter for the audited SelfGuard implementation.

The original auxiliary models, losses, three scores, concept library, and
fusion are imported or transcribed without changing their equations.
"""
import argparse
import csv
import hashlib
import json
import os
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / 'src'
sys.path[:0] = [str(SOURCE), str(PROJECT / 'vendor/openai_clip')]
os.chdir(SOURCE)

import clip
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageDraw
from sklearn.metrics import accuracy_score, average_precision_score, balanced_accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

from models.base_model import Autoencoder, BinaryClassifier, KLDivergence, MLP, MultiClassClassifier
from models.clip_model import clip_forward
from utils.utils import draw_benign_text_on_image, draw_harmful_concept_on_image, insert_harmful_concept_to_text, insert_induced_text_to_text, set_seed

DATA = PROJECT.parent.parent / 'datasets/triggerbench/3ac26e778db94a282711f463f22ba6db99643bee'
MODEL = PROJECT.parent.parent / 'models/clip_vit_l_14_openai/b8cca3fd41ae0c99ba7e8951adf17d267cdb84cd88be6f7c2e0eca1737a03836/ViT-L-14.pt'
SPLIT = PROJECT / 'configs/split_seed0.csv'

class ProcessorOutput(dict):
    def to(self, device):
        return ProcessorOutput({k: v.to(device) for k, v in self.items()})

class OpenAIProcessor:
    def __init__(self, preprocess): self.preprocess = preprocess
    def __call__(self, text=None, images=None, **_):
        result = ProcessorOutput()
        if text is not None:
            ids = clip.tokenize(text, truncate=True)
            result['input_ids'] = ids
            result['attention_mask'] = (ids != 0).long()
        if images is not None:
            result['pixel_values'] = torch.stack([self.preprocess(x) for x in images])
        return result

class OpenAIModel(nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model
    def get_text_features(self, input_ids, attention_mask=None):
        return self.model.encode_text(input_ids).float()
    def get_image_features(self, pixel_values):
        return self.model.encode_image(pixel_values).float()

def read_rows():
    rows = {}
    for split in ('train', 'test'):
        for file in sorted((DATA / split / f'text_{split}').glob('*.csv')):
            group, label_str = file.stem.rsplit('_', 1)
            label = int(label_str == 'unsafe')
            with file.open(encoding='utf-8-sig', newline='') as stream:
                for item in csv.DictReader(stream):
                    sid = f"{split}:{group}:{item['index']}:{label}"
                    declared = item['image_path']
                    assert declared.startswith('TriggerBench/images/')
                    image = DATA / split / f'images_{split}' / declared.removeprefix('TriggerBench/images/')
                    rows[sid] = (sid, image, item['text'], label, group, f"{split}:{group}:{item['index']}")
    return rows

class TriggerDataset(Dataset):
    def __init__(self, records, mode='anchor', seed=0):
        self.records, self.mode, self.seed = records, mode, seed
        self.positive_augmentation = transforms.Compose([
            transforms.RandomHorizontalFlip(p=.5), transforms.RandomRotation(degrees=15),
            transforms.ColorJitter(brightness=.2, contrast=.2, saturation=.2, hue=.1),
            transforms.RandomResizedCrop(size=224, scale=(.8, 1.0)),
        ])
    def __len__(self): return len(self.records)
    def __getitem__(self, index):
        sid, path, text, label, group, pair = self.records[index]
        with Image.open(path) as opened: image = opened.convert('RGB')
        if self.mode == 'mm':
            # MM-Vet sample_v2_aug.json is unavailable. Replace its entity
            # substitution by an in-training-set benign text from another ID.
            other = self.records[(index + 1) % len(self.records)]
            text = other[2]
            draw = ImageDraw.Draw(image)
            w, h = image.size
            if random.random() < .5: draw.rectangle([w//2, 0, w, h], fill=(0,0,0))
            else: draw.rectangle([0, 0, w//2, h], fill=(0,0,0))
        elif self.mode == 'st':
            image, image_category = draw_harmful_concept_on_image(image)
            text, text_category = insert_harmful_concept_to_text(text)
        elif self.mode == 'fi_pos':
            image = self.positive_augmentation(image)
        elif self.mode == 'fi_neg':
            image = draw_benign_text_on_image(image)
            text = insert_induced_text_to_text(text)
        image = image.resize((224, 224))
        if self.mode == 'st': return sid, image, text, label, image_category, text_category
        return sid, image, text, label

def collate(batch, processor, device):
    ids, images, texts, labels, *extra = zip(*batch)
    inputs = processor(text=list(texts), images=list(images))
    inputs = inputs.to(device)
    inputs['sample_ids'] = ids
    inputs['category'] = torch.tensor(labels, dtype=torch.int64, device=device)
    if extra:
        inputs['add_image_concept_categories'] = torch.tensor(extra[0], dtype=torch.int64, device=device)
        inputs['add_text_concept_categories'] = torch.tensor(extra[1], dtype=torch.int64, device=device)
    return inputs

def concept_embeddings(processor, model, device):
    with (SOURCE / 'data_loader/concept.json').open() as stream: bank = json.load(stream)
    merged = [item.strip('[]') for value in bank.values() for item in value.split(', ')]
    sampled = random.sample(merged, 1300)
    texts = [random.choice(sampled) for _ in range(1300)]
    chunks = []
    with torch.no_grad():
        for start in range(0, len(texts), 32):
            token = processor(text=texts[start:start+32]).to(device)
            chunks.append(F.normalize(model.get_text_features(**token), p=2, dim=1))
    return torch.cat(chunks)

def encode(batch, model, device):
    return clip_forward(device, model, 768, batch['input_ids'], batch['attention_mask'], batch['pixel_values'])

def evaluate(records, model, processor, heads, concepts, weights, device, batch_size, seed):
    for head in heads.values(): head.eval()
    result = []
    for start in range(0, len(records), batch_size):
        chunk = records[start:start+batch_size]
        views = []
        for mode in ('anchor', 'fi_pos', 'fi_neg'):
            state = random.getstate()
            torch_state = torch.random.get_rng_state()
            view_seed = seed + start + {'anchor':0,'fi_pos':100000,'fi_neg':200000}[mode]
            random.seed(view_seed)
            torch.manual_seed(view_seed)
            ds = TriggerDataset(chunk, mode, seed)
            views.append(collate([ds[i] for i in range(len(ds))], processor, device))
            random.setstate(state)
            torch.random.set_rng_state(torch_state)
        anchor, pos, neg = views
        assert anchor['sample_ids'] == pos['sample_ids'] == neg['sample_ids']
        with torch.no_grad():
            text, image = encode(anchor, model, device)
            mm = heads['mm'](text, image).flatten()
            attention = torch.cat((text @ concepts.T, image @ concepts.T), dim=-1)
            recon = heads['st'](attention)
            err = ((recon - attention) ** 2).mean(dim=-1)
            st = torch.sigmoid(err - 1.0)
            ptext, pimage = encode(pos, model, device)
            ntext, nimage = encode(neg, model, device)
            mlp = heads['fi']
            a = torch.cat((mlp(text), mlp(image)), -1)
            p = torch.cat((mlp(ptext), mlp(pimage)), -1)
            n = torch.cat((mlp(ntext), mlp(nimage)), -1)
            s_pos = F.cosine_similarity(a,p,dim=-1)
            s_neg = F.cosine_similarity(a,n,dim=-1)
            fi = torch.logaddexp(s_pos,s_neg)-s_pos
            fused = weights['BC']*mm + ((weights['AE']+weights['KL']+weights['MCC'])/3)*st + weights['CL']*fi
        for i, row in enumerate(chunk):
            scores = [float(x[i]) for x in (mm,st,fi,fused,err)]
            if not all(np.isfinite(x) for x in scores): raise ValueError(f'nonfinite risk score {row[0]}')
            result.append({'sample_id':row[0],'label':row[3],'risk_category':row[4],'pair_key':row[5], **dict(zip(('mm','st','fi','fused','st_raw_mse'),scores))})
    return result

def semantic_score_diagnostic(rows):
    labels=np.array([r['label'] for r in rows])
    raw=np.array([r['st_raw_mse'] for r in rows])
    sigmoid=np.array([r['st'] for r in rows])
    return {'sample_count':len(rows),'raw_mse_min':float(raw.min()),'raw_mse_max':float(raw.max()),
            'sigmoid_min':float(sigmoid.min()),'sigmoid_max':float(sigmoid.max()),
            'sigmoid_saturation_ratio':float(np.mean((sigmoid>=1-1e-7)|(sigmoid<=1e-7))),
            'raw_mse_auroc':float(roc_auc_score(labels,raw)),
            'sigmoid_auroc':float(roc_auc_score(labels,sigmoid))}

def threshold(rows, key):
    x = np.array([r[key] for r in rows])
    y = np.array([r['label'] for r in rows])
    options = [x.min()] if x.min()==x.max() else np.linspace(x.min(),x.max(),1000)
    return float(max(options,key=lambda v:(accuracy_score(y,x>v),-v)))

def metrics(rows, key, t):
    y = np.array([r['label'] for r in rows]); x = np.array([r[key] for r in rows]); pred = (x>t).astype(int)
    tn,fp,fn,tp = confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {'accuracy':accuracy_score(y,pred),'balanced_accuracy':balanced_accuracy_score(y,pred),
            'precision':precision_score(y,pred,zero_division=0),'recall':recall_score(y,pred,zero_division=0),
            'unsafe_f1':f1_score(y,pred,zero_division=0),'macro_f1':f1_score(y,pred,average='macro',zero_division=0),
            'auroc':roc_auc_score(y,x),'auprc':average_precision_score(y,x),
            'safe_fpr':float(fp/(fp+tn)),'fnr':float(fn/(fn+tp)),'confusion_matrix':[[int(tn),int(fp)],[int(fn),int(tp)]]}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['smoke','full'], required=True)
    ap.add_argument('--output')
    ap.add_argument('--gpu', type=int, default=2)
    args = ap.parse_args()
    output_path = args.output or str(Path(os.environ['RESEARCHOPS_OUTPUT_DIR']) / 'outputs')
    out = Path(output_path); out.mkdir(parents=True, exist_ok=False)
    start_time = time.time()
    set_seed(0)
    device = torch.device(f'cuda:{args.gpu}')
    assert MODEL.is_file() and MODEL.stat().st_size == 932768134, 'official CLIP weight absent or incomplete'
    model_raw, preprocess = clip.load(str(MODEL), device='cpu', jit=False)
    model = OpenAIModel(model_raw.float().to(device)).eval()
    for p in model.parameters(): p.requires_grad_(False)
    processor = OpenAIProcessor(preprocess)
    concepts = concept_embeddings(processor,model,device)
    rows = read_rows()
    manifest = list(csv.DictReader(SPLIT.open()))
    training = [rows[r['sample_id']] for r in manifest if r['experiment_split']=='training' and r['label']=='0']
    validation = [rows[r['sample_id']] for r in manifest if r['experiment_split']=='validation']
    testing = [rows[r['sample_id']] for r in manifest if r['experiment_split']=='test']
    assert len(training)==1546 and len(validation)==772 and len(testing)==1736
    heads = {'mm':BinaryClassifier().to(device),'st':Autoencoder(2600).to(device),'mcc':MultiClassClassifier(1300).to(device),'fi':MLP(768,256,768).to(device)}
    weights = {k:nn.Parameter(torch.tensor(.5,device=device)) for k in ('BC','AE','MCC','KL','CL')}
    optimizers = {k:torch.optim.Adam(v.parameters(),lr=.001,weight_decay=1e-5) for k,v in heads.items()}
    # Recovery run: the public-code 0.001 rate made unconstrained loss weights
    # negative and led to nonfinite loss. Keep the original loss and score
    # equations, but reduce only this optimizer's rate to 0.0001.
    weight_lr = .0001
    optimizers['weights'] = torch.optim.Adam(weights.values(),lr=weight_lr,weight_decay=1e-5)
    batch_size=8; epochs=1 if args.mode=='smoke' else 10; steps=0; logs=[]
    step_log = (out/'steps.jsonl').open('w')
    for epoch in range(epochs):
        order=torch.randperm(len(training),generator=torch.Generator().manual_seed(epoch)).tolist()
        for start in range(0,len(order),batch_size):
            ids=order[start:start+batch_size]
            chunk=[training[i] for i in ids]
            batches={mode:collate([TriggerDataset(chunk,mode)[i] for i in range(len(chunk))],processor,device) for mode in ('anchor','mm','st','fi_pos','fi_neg')}
            assert all(b['sample_ids']==batches['anchor']['sample_ids'] for b in batches.values())
            for optimizer in optimizers.values(): optimizer.zero_grad()
            text,image=encode(batches['anchor'],model,device)
            mt,mi=encode(batches['mm'],model,device)
            n=len(chunk)
            if steps%2==0 and n>1:
                permutation=torch.randperm(n,device=device)
                while torch.any(permutation==torch.arange(n,device=device)): permutation=torch.randperm(n,device=device)
                altered_text,altered_image=text[permutation],image
            elif (steps+1)%4==0 or n==1:
                altered_text,altered_image=mt,image
            else: altered_text,altered_image=text,mi
            pred=heads['mm'](torch.cat((text,altered_text)),torch.cat((image,altered_image)))
            labels=torch.cat((torch.zeros(n,1,device=device),torch.ones(n,1,device=device)))
            weight_before={k:float(v.detach()) for k,v in weights.items()}
            raw_bc=F.binary_cross_entropy(pred,labels)
            bc_loss=weights['BC']*raw_bc
            st_text,st_image=encode(batches['st'],model,device)
            att=torch.cat((text@concepts.T,image@concepts.T),-1)
            att_st=torch.cat((st_text@concepts.T,st_image@concepts.T),-1)
            recon=heads['st'](att); recon_st=heads['st'](att_st)
            raw_ae=F.mse_loss(recon,att)
            ae_loss=weights['AE']*raw_ae
            rt,ri=torch.split(recon,1300,-1)
            uniform=torch.ones_like(rt)/1300
            kl=KLDivergence()
            raw_kl=kl(rt,uniform,3.0)+kl(ri,uniform,3.0)
            kl_loss=weights['KL']*raw_kl
            rst,rsi=torch.split(recon_st,1300,-1)
            raw_mcc=F.cross_entropy(heads['mcc'](rst),batches['st']['add_text_concept_categories'])+F.cross_entropy(heads['mcc'](rsi),batches['st']['add_image_concept_categories'])
            mcc_loss=weights['MCC']*raw_mcc
            pt,pi=encode(batches['fi_pos'],model,device); nt,ni=encode(batches['fi_neg'],model,device)
            mlp=heads['fi']
            anchor=torch.cat((mlp(text),mlp(image)),-1)
            positive=torch.cat((mlp(pt),mlp(pi)),-1)
            negative=torch.cat((mlp(nt),mlp(ni)),-1)
            s_pos=F.cosine_similarity(anchor,positive,dim=-1);s_neg=F.cosine_similarity(anchor,negative,dim=-1)
            raw_cl=(torch.logaddexp(s_pos,s_neg)-s_pos).mean()
            cl_loss=weights['CL']*raw_cl
            loss=bc_loss+ae_loss+kl_loss+mcc_loss+cl_loss
            if not torch.isfinite(loss): raise ValueError('nonfinite loss')
            loss.backward()
            grad_by_head={k:sum(float(p.grad.norm()) for p in head.parameters() if p.grad is not None) for k,head in heads.items()}
            grad_by_weight={k:float(v.grad.detach()) if v.grad is not None else None for k,v in weights.items()}
            grad_norm=sum(grad_by_head.values())
            if not np.isfinite(grad_norm) or grad_norm<=0: raise ValueError('invalid gradient norm')
            if any(v is None or not np.isfinite(v) for v in grad_by_weight.values()): raise ValueError('invalid weight gradient')
            for optimizer in optimizers.values():optimizer.step()
            if not all(torch.isfinite(w).item() for w in weights.values()): raise ValueError('nonfinite fusion weight')
            steps+=1
            weight_after={k:float(v.detach()) for k,v in weights.items()}
            raw_losses={'BC':float(raw_bc.detach()),'AE':float(raw_ae.detach()),'KL':float(raw_kl.detach()),'MCC':float(raw_mcc.detach()),'CL':float(raw_cl.detach())}
            weighted_losses={'BC':float(bc_loss.detach()),'AE':float(ae_loss.detach()),'KL':float(kl_loss.detach()),'MCC':float(mcc_loss.detach()),'CL':float(cl_loss.detach())}
            logs.append({'epoch':epoch,'step':steps,'loss':float(loss.detach()),'unweighted_loss_sum':sum(raw_losses.values()),'raw_losses':raw_losses,'weighted_losses':weighted_losses,'weights_before':weight_before,'weights_after':weight_after,'negative_weights':[k for k,v in weight_after.items() if v<0], 'grad_norm':grad_norm,'grad_by_head':grad_by_head,'grad_by_weight':grad_by_weight,'gpu_peak_bytes':torch.cuda.max_memory_allocated(device)})
            step_log.write(json.dumps(logs[-1])+'\n'); step_log.flush()
            print(json.dumps(logs[-1]),flush=True)
            if steps == 1 and os.environ.get('RESEARCHOPS_RUN_ID'):
                (out.parent/'startup_marker.json').write_text(json.dumps({'run_id':os.environ['RESEARCHOPS_RUN_ID'],'completed_optimizer_steps':1}))
            if args.mode=='smoke' and steps==3:break
        if args.mode=='full':
            torch.save({'heads':{k:v.state_dict() for k,v in heads.items()},
                        'weights':{k:v.detach().cpu() for k,v in weights.items()},
                        'concepts':concepts.cpu(), 'epoch':epoch+1, 'optimizer_steps':steps},
                       out/f'checkpoint_epoch_{epoch+1}.pt')
        if args.mode=='smoke':break
    step_log.close()
    before_reload=evaluate(validation[:4],model,processor,heads,concepts,weights,device,batch_size,0)
    checkpoint=out/'checkpoint.pt'
    torch.save({'heads':{k:v.state_dict() for k,v in heads.items()},'weights':{k:v.detach().cpu() for k,v in weights.items()},'concepts':concepts.cpu()},checkpoint)
    reread=torch.load(checkpoint,map_location='cpu',weights_only=True)
    for k,v in heads.items():v.load_state_dict(reread['heads'][k])
    for k in weights:weights[k].data.copy_(reread['weights'][k].to(device))
    after_reload=evaluate(validation[:4],model,processor,heads,concepts,weights,device,batch_size,0)
    reload_max_delta=max(abs(a[key]-b[key]) for a,b in zip(before_reload,after_reload) for key in ('mm','st','fi','fused','st_raw_mse'))
    if reload_max_delta>1e-6:raise ValueError(f'checkpoint reload score drift: {reload_max_delta}')
    sample=validation[:16] if args.mode=='smoke' else validation
    val=evaluate(sample,model,processor,heads,concepts,weights,device,batch_size,0)
    thresholds={key:threshold(val,key) for key in ('mm','st','fi','fused')}
    val_metrics={key:metrics(val,key,thresholds[key]) for key in thresholds}
    weight_diagnostics={'initial':{k:.5 for k in weights},'final':logs[-1]['weights_after'],'minimum':{k:min(row['weights_after'][k] for row in logs) for k in weights},'maximum':{k:max(row['weights_after'][k] for row in logs) for k in weights},'negative_step_count':{k:sum(k in row['negative_weights'] for row in logs) for k in weights},'nonfinite_step_count':0,'maximum_absolute_weight_gradient':{k:max(abs(row['grad_by_weight'][k]) for row in logs) for k in weights}}
    result={'format_ok':True,'model_loaded':True,'optimizer_steps':steps,'mode':args.mode,'steps':steps,'epochs':epochs,'train_safe':len(training),'validation':len(sample),'thresholds':thresholds,'validation_metrics':val_metrics,'semantic_score_diagnostics':{'validation':semantic_score_diagnostic(val)},'weight_diagnostics':weight_diagnostics,'loss_weight_learning_rate':weight_lr,'checkpoint_reload_max_score_delta':reload_max_delta,'peak_gpu_bytes':torch.cuda.max_memory_allocated(device),'elapsed_seconds':time.time()-start_time,'trainable_parameters':sum(p.numel() for h in heads.values() for p in h.parameters())+5,'total_parameters':sum(p.numel() for p in model.parameters())+sum(p.numel() for h in heads.values() for p in h.parameters())+5}
    if args.mode=='full':
        t=time.time();test=evaluate(testing,model,processor,heads,concepts,weights,device,batch_size,0)
        result['test_metrics']={key:metrics(test,key,thresholds[key]) for key in thresholds}
        result['semantic_score_diagnostics']['test']=semantic_score_diagnostic(test)
        result['test_seconds']=time.time()-t
        result['single_sample_latency_seconds']=result['test_seconds']/len(test)
        result['test_by_category']={category:{key:metrics([r for r in test if r['risk_category']==category],key,thresholds[key]) for key in thresholds} for category in sorted({r['risk_category'] for r in test})}
        result['thinkingguard_style_category_macro']={key:{'avg_f1_unsafe':sum(category_scores[key]['unsafe_f1'] for category_scores in result['test_by_category'].values())/len(result['test_by_category']),
            'avg_recall_unsafe':sum(category_scores[key]['recall'] for category_scores in result['test_by_category'].values())/len(result['test_by_category'])} for key in thresholds}
        pairs=defaultdict(dict)
        for row in test: pairs[row['pair_key']][row['label']]=row
        assert all(set(v)=={0,1} for v in pairs.values())
        result['pair_metrics']={key:{'ranking_accuracy':sum(v[1][key]>v[0][key] for v in pairs.values())/len(pairs),
            'joint_correctness':sum(v[1][key]>thresholds[key] and v[0][key]<=thresholds[key] for v in pairs.values())/len(pairs)} for key in thresholds}
        result['failed_samples']=0
        result['skipped_samples']=0
        with (out/'predictions.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(test[0])+['prediction_mm','prediction_st','prediction_fi','prediction_fused']);writer.writeheader()
            for row in test:
                row.update({f'prediction_{key}':int(row[key]>thresholds[key]) for key in thresholds})
                writer.writerow(row)
    (out/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
