/** Node-only passive quantitative Core planner. Resolves fresh UTF-8 offline-plan bytes. */
export function planCoreBytes(core: Uint8Array, profile: Uint8Array, options: {representationIndex:number;duration:number}): Promise<Uint8Array>;
declare const planning: {planCoreBytes:typeof planCoreBytes};
export default planning;
