import { describe, expect, it } from 'vitest';
import { stageMachine, modeFor } from './stageMachine';
describe('Stage transitions',()=>{
 it('preserves illegal transitions',()=>expect(stageMachine('ingesting',{type:'mode',mode:'speaking'})).toBe('ingesting'));
 it('supports ingestion and review',()=>{expect(stageMachine('idle',{type:'mode',mode:'ingesting'})).toBe('ingesting');expect(stageMachine('ingesting',{type:'mode',mode:'ready'})).toBe('ready');});
 it('projects voice modes',()=>expect(modeFor('listening',false,undefined,false)).toBe('listening'));
});
