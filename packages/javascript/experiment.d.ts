/** Experimental Node-only Core quantitative dossier subset; no transport in load. */
export interface PreparedExperiment {
  trials: Array<{ordinal:number;trial_id:string;record:Record<string,string>;plan_file:string}>;
  totalRequestedDuration: number;
  context: unknown;
  plans: Uint8Array[];
}
export function loadPreparedExperiment(directory:string):Promise<PreparedExperiment>;
/** Explicit trusted factory returns the installed LifecycleClient contract. */
export function runPreparedExperiment(directory:string,connect:()=>Promise<unknown>,options:{
  expectedDeviceId:string;
  onProgress?:(report:any)=>void|Promise<void>;
  stopRequested?:(report:any)=>boolean|Promise<boolean>;
}):Promise<any>;
