export type Mode = 'idle'|'ingesting'|'ready'|'listening'|'thinking'|'speaking'|'reviewing';
export type Action = {type:'mode';mode:Mode};
const allowed: Record<Mode, readonly Mode[]> = {
  idle:['ingesting','ready','listening','reviewing','thinking'],
  ingesting:['ready','idle','reviewing'], ready:['idle','ingesting','listening','thinking','reviewing'],
  listening:['idle','thinking','reviewing'], thinking:['idle','ready','speaking','reviewing'],
  speaking:['idle','listening','ready','reviewing'], reviewing:['idle','ready','ingesting','listening','thinking','speaking'],
};
export function stageMachine(state:Mode, action:Action):Mode {
  return state===action.mode || allowed[state].includes(action.mode) ? action.mode : state;
}
export function modeFor(phase:string,busy:boolean,stage:string|undefined,panel:boolean):Mode {
  if(panel) return 'reviewing';
  if(phase==='speaking') return 'speaking';
  if(['listening','connecting','transcribing'].includes(phase)) return 'listening';
  if(stage && !['ready','error'].includes(stage) && busy) return 'ingesting';
  if(busy) return 'thinking';
  return stage==='ready'?'ready':'idle';
}
