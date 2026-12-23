/** Passive independent Node receipt/untargeted quantitative Observation join.
 * Exact originals retained; throws for invalid/unsupported inputs. No transport.
 * report8MiB, observations1MiB, bindings64KiB, output32MiB. */
export function analyzeExperiment(directory:string,report:Uint8Array,observations:Uint8Array,bindings:Uint8Array):Promise<Uint8Array>;
declare const api:{analyzeExperiment:typeof analyzeExperiment};
export default api;
