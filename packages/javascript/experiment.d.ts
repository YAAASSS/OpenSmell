/** Experimental Node-only Core quantitative (single or composed) and retained Scent-literal dossier subsets. */
export interface Snapshot {encoding:'base64';data:string;sha256:string;byte_count:number}
export interface Trial {ordinal:number;trial_id:string;record:Record<string,string>;plan_file:string}
export interface Execution {request_id:string;execution_id:string|null;state:'accepted'|'running'|'completed'|'stopped'|'rejected'|'unknown';[key:string]:unknown}
export interface Plan {duration:number;commands:Array<{channel:number;intensity:number}>;extra?:unknown}
export interface ExperimentClient {
  readonly deviceId:string;
  readonly capabilities:{min_duration:number;max_duration:number;channels:Array<{channel:number;min_intensity:number;max_intensity:number}>};
  readonly execution:Execution|null;
  render(plan:Plan,options:{requestId:string}):Promise<Execution>;
  status(id:string|null):Promise<Execution>;
  stop(id:string|null):Promise<Execution>;
  close():void;
}
export interface Context {manifest:Snapshot;retained_inputs:Record<string,Snapshot>;trial_order:Trial[]}
export interface PreparedExperiment {trials:Trial[];totalRequestedDuration:number;context:Context;plans:Uint8Array[]}
export interface ExperimentReport {
  format:'org.opensmell.experimental.node-experiment';version:'0.1';experimental:true;physical_validation:false;
  status:string;stop_requested:boolean;scope:string;detail?:string;capabilities?:ExperimentClient['capabilities'];
  prepared_experiment:Context;
  steps:Array<Trial & {input:Snapshot;state:string;request_id?:string;execution?:Execution|null}>;
}
/** Passive regular-file snapshots only; no client or transport. */
export function loadPreparedExperiment(directory:string):Promise<PreparedExperiment>;
/** All trials preflight before an explicit trusted, lazy LifecycleClient factory. */
export function runPreparedExperiment(directory:string,connect:()=>Promise<ExperimentClient>,options:{
  expectedDeviceId:string;
  onProgress?:(report:ExperimentReport)=>void|Promise<void>;
  stopRequested?:(report:ExperimentReport)=>boolean|Promise<boolean>;
}):Promise<ExperimentReport>;

/** Passive0.2 compilation. Exact original bytes retained, all trials preflight before
 * exclusive directory creation. Parent must exist; late I/O can leave incomplete output. */
export function prepareExperimentProfiles(table:Uint8Array,graph:Uint8Array,profiles:Uint8Array,directory:string):Promise<Record<string,unknown>>;

/** Explicit per-trial raw literal Scent policy bytes; no inferred selection/order. */
export function prepareScentExperiment(table:Uint8Array,graph:Uint8Array,policies:Record<string,Uint8Array>,directory:string):Promise<Record<string,unknown>>;
