type Event = {stage?:string;type?:string};
type Handler = (events:readonly Event[]) => void;
const handlers = new Set<Handler>();
let pending:Event[] = [], frame=0;
export const eventBus = {
  backpressure:0,
  publish(event:Event) {
    pending.push(event); this.backpressure=Math.max(this.backpressure,pending.length);
    if(!frame) frame=requestAnimationFrame(() => { frame=0; const batch=pending;pending=[];handlers.forEach(fn=>fn(batch)); });
  },
  subscribe(handler:Handler) { handlers.add(handler);return ()=>{handlers.delete(handler);}; },
  dispose() { cancelAnimationFrame(frame);frame=0;pending=[];handlers.clear(); },
};
