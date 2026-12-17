// The ONLY contract between the UI and any backend. Map your backend to these.
export type IngestEvent =
  | { type: 'ingest_start'; name: string; pages?: number; total?: number }
  | { type: 'extract_progress'; done: number; total?: number }
  | { type: 'chunk_created'; index: number; page: number; tokens: number; overlap: number; text?: string }
  | { type: 'embedding_batch'; done: number; total?: number }
  | { type: 'index_progress'; done: number; total: number }
  | { type: 'ingest_ready'; ms: number }
  | { type: 'ingest_error'; message: string };

export interface AskHandlers {
  onRetrieved(chunkIndexes: number[]): void; // chunks used for the answer
  onToken(text: string): void;               // streamed answer text
  onDone(citations: string[]): void;         // e.g. ["S1","S2"]
  onNote(text: string): void;                // refusal, clarification or error, spoken as-is
}

export interface RagApi {
  mode: 'mock' | 'live';
  ingest(file: File, emit: (e: IngestEvent) => void): Promise<void>;
  ask(question: string, handlers: AskHandlers): Promise<void>;
  stop(): void;
}
