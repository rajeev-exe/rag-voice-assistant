# Learning validation

Ingestion: Why overlap windows? Why use physical page numbers? How would you detect poor PDF extraction?
Persistence: Why hash full content? Why lock writes? Why are two atomic file replacements not a transaction?
Retrieval: How does BM25 rank a chunk? Why normalize embeddings? Why combine ranks rather than raw BM25 and cosine scores?
Generation: Why does a valid citation ID not prove a claim? When is evidence sent to Groq? What happens without a key?

Snapshot: What failure leaves old data readable? Why are vectors invalidated before committing? What durability risks remain?
Scope and evaluation: Why filter before top K? What does page hit@5 measure? Why may an unlabelled relevant page be counted as a miss?
Voice: When is audio sent externally? How does browser playback differ from transcription? Why do mocked tests not prove live voice behavior?

Provider routing: What must be authorized before evidence leaves the laptop? Why must a free route still have limits? What does the actual model field tell us?
Progress and UI: Which events represent completed work? Why is an ETA uncertain? How can embedding progress differ from model-download time?
Profiles: Why record the chunk profile? Why might smaller windows hurt context? How would you compare profiles fairly?
