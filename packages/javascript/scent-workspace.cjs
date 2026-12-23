'use strict';
// Installed passive starter. Preparation never reads an executable from metadata.
const fs=require('node:fs'),path=require('node:path');
const {sha,need}=require('./json.cjs');
const {importScentBytes}=require('./scent-import.cjs');
const {prepareScentExperiment}=require('./experiment.cjs');
const FILES=['README.md','source.xml','source.json','policy-a.json','policy-b.json','trials.csv','device.cjs'];
function read(root,name,limit){
  const file=path.join(root,name);need(fs.lstatSync(file).isFile(),'Regular input required: '+name);
  const fd=fs.openSync(file,fs.constants.O_RDONLY|(fs.constants.O_NOFOLLOW||0)|(fs.constants.O_NONBLOCK||0));
  try{need(fs.fstatSync(fd).isFile(),'Regular input required');const b=Buffer.alloc(limit+1);let n=0,k;
    while(n<b.length&&(k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;
    need(n<=limit,'Input exceeds bound: '+name);return b.subarray(0,n);
  }finally{fs.closeSync(fd);}
}
function initScentWorkspace(directory){
  const root=path.join(__dirname,'scent-starter');
  const files=Object.fromEntries(FILES.map(n=>[n,read(root,n,262144)]));
  const result={format:'org.opensmell.experimental.node-scent-starter',version:'0.1',status:'created',experimental:true,execution:'not_attempted',physical_validation:false,
    data_basis:'Wholly authored Scent source and literal A/B/A software policies; no empirical measurement',
    files:Object.fromEntries(FILES.map(n=>[n,{sha256:sha(files[n]),byte_count:files[n].length}])),
    limits:['Template hashes identify copied bytes, not signatures or edited-file validity.','No automatic import, planning, process, transport or measurement.','Explicit effect IDs, source-bound policies and separate trusted software command required.']};
  fs.mkdirSync(directory);
  fs.writeFileSync(path.join(directory,'workspace.json'),'{"status":"incomplete","execution":"not_attempted"}\n',{flag:'wx'});
  for(const name of FILES)fs.writeFileSync(path.join(directory,name),files[name],{flag:'wx'});
  fs.writeFileSync(path.join(directory,'workspace.pending'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  fs.renameSync(path.join(directory,'workspace.pending'),path.join(directory,'workspace.json'));return result;
}
async function prepareScentWorkspace(directory,effectIds,outputDirectory){
  const xml=read(directory,'source.xml',262144),decl=read(directory,'source.json',65536);
  const a=read(directory,'policy-a.json',65536),b=read(directory,'policy-b.json',65536),table=read(directory,'trials.csv',65536);
  const graph=importScentBytes(xml,decl,effectIds);
  // The authored starter binds exactly these three IDs. General caller tables
  // use the existing prepareScentExperiment API with explicit per-trial policies.
  return prepareScentExperiment(table,graph,{a1:a,b,a2:a},outputDirectory);
}
module.exports={initScentWorkspace,prepareScentWorkspace};
