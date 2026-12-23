/** Passive authored source/CSV/policy/software starter. Parent must exist; exclusive new output.
 * No process, planning or transport. Late I/O can leave incomplete output. */
export function initScentWorkspace(directory:string):Record<string,unknown>;
/** Revalidate exact inputs through existing importer/compiler; no manifest trust or rebinding.
 * Explicit effect order, fixed a1/b/a2 policy assignment. No process or transport. */
export function prepareScentWorkspace(directory:string,effectIds:readonly string[],outputDirectory:string):Promise<Record<string,unknown>>;
declare const api:{initScentWorkspace:typeof initScentWorkspace;prepareScentWorkspace:typeof prepareScentWorkspace};
export default api;
