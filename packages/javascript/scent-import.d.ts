/** Passive experimental MPEG-V2010 flat untimed Scent projection. Throws on invalid
 * input. Original UTF-8 XML <=256KiB/declaration <=64KiB retained exactly; choose
 * 1..16 distinct ASCII effect IDs. Fresh graph <=1MiB; no transport or inference. */
export function importScentBytes(xml: Uint8Array, declaration: Uint8Array, effectIds: readonly string[]): Uint8Array;
declare const api: {importScentBytes: typeof importScentBytes};
export default api;
