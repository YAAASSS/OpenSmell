"""Prepare one pinned UCI270 research reference; no downloads/corpus redistribution."""
import argparse,json,zipfile,hashlib,pathlib

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive",type=pathlib.Path)
parser.add_argument("--output-directory",type=pathlib.Path,required=True)
args=parser.parse_args()
from opensmell.experimental.gas_sensor import import_gas_sensor_batch,gas_sensor_feature_csv
base=args.output_directory
zpath=args.archive
with zpath.open('rb') as stream: archive=stream.read(12*1048576+1)
if len(archive)>12*1048576: raise ValueError('Reference archive exceeds12MiB')
if hashlib.sha256(archive).hexdigest()!='98fe3a30981a222dd4518fbcc3dddd45d5c0ce9b03ef6dc6fe5cf7a04cfbff5e': raise ValueError('Pinned reference archive hash mismatch')
base.mkdir(parents=True,exist_ok=False)
result={'archive_sha256':hashlib.sha256(archive).hexdigest(),'archive_byte_count':len(archive),'partitions':{}}
with zipfile.ZipFile(zpath) as z:
 for part,batch in [('train',1),('test',2)]:
  raw=z.read(f'batch{batch}.dat');lines=raw.splitlines(keepends=True);rows=[]
  for code in range(1,7):
   selected=[i for i,line in enumerate(lines,1) if line.startswith(str(code).encode()+b';')][:2]
   assert len(selected)==2;rows.extend(selected)
  source={'name':'UCI Gas Sensor Array Drift at Different Concentrations (270)',
   'url':'https://archive.ics.uci.edu/dataset/270/gas+sensor+array+drift+dataset+at+different+concentrations',
   'kind':'dataset','license':'UCI panel CC BY4.0; dataset body research-only/noncommercial notice also retained; discrepancy not resolved. Local research trial; corpus not redistributed.',
   'preparation':f'Explicit first two physical records per class1..6 in batch{batch}, class order; no shuffle or tuning; concentration not a feature.',
   'citations':['Vergara et al. Chemical gas sensor drift compensation using classifier ensembles (2012)', 'Rodriguez-Lujan et al. On the calibration of sensor arrays for pattern recognition using the minimal number of experiments (2014)'],
   'archive':{'sha256':result['archive_sha256'],'byte_count':len(archive)},'selected_rows':rows,'source_notice_checked':'2026-12-07'}
  source_raw=(json.dumps(source,indent=2)+'\n').encode();graph=import_gas_sensor_batch(raw,rows=rows,batch=batch,source_raw=source_raw)
  (base/(part+'.osmell')).write_bytes(graph);(base/(part+'.csv')).write_bytes(gas_sensor_feature_csv(graph));(base/(part+'-source.json')).write_bytes(source_raw)
  result['partitions'][part]={'batch':batch,'rows':rows,'input_sha256':hashlib.sha256(raw).hexdigest(),'input_bytes':len(raw),'graph_sha256':hashlib.sha256(graph).hexdigest()}
(base/'preparation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
