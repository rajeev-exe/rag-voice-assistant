"""Explicit allowlist for the in-app learning reader."""
from pathlib import Path
FILES = (
'00_START_HERE.md','01_PROJECT_OVERVIEW.md','02_INSTALLATION_AND_EXECUTION.md',
'03_FREE_API_CONFIGURATION.md','04_PIPELINE_01_KNOWLEDGE_STUDIO.md',
'05_PIPELINE_02_AI_ASSISTANT.md','06_PIPELINE_03_VOICE_INTELLIGENCE.md',
'07_PYTHON_CODE_WALKTHROUGH.md','08_AI_MODELS_AND_ALGORITHMS.md',
'09_SYSTEM_DESIGN_AND_ARCHITECTURE.md','10_AI_ORCHESTRATION_AND_AGENTIC_RAG.md',
'11_AI_EVALUATION_AND_TESTING.md','12_INTERVIEW_QUESTIONS_AND_ANSWERS.md',
'13_PROJECT_DEMONSTRATION_SCRIPT.md','14_CURRENT_STATUS_AND_LIMITATIONS.md',
'15_TROUBLESHOOTING.md','16_FUTURE_PRODUCT_ROADMAP.md','17_LEARNING_CHECKLIST.md')
ROOT=Path(__file__).resolve().parent.parent / 'reader'

def read_document(name):
    if name not in FILES: raise ValueError('Document is not in the reader allowlist')
    text=(ROOT/name).read_text(encoding='utf-8')
    additions={
        '09_SYSTEM_DESIGN_AND_ARCHITECTURE.md':['architecture.md','scaling.md'],
        '11_AI_EVALUATION_AND_TESTING.md':['failures.md'],
        '12_INTERVIEW_QUESTIONS_AND_ANSWERS.md':['interview-map.md'],
        '06_PIPELINE_03_VOICE_INTELLIGENCE.md':['latency.md','voice-tests.md'],
    }
    sections=[(ROOT.parent/'docs'/f).read_text(encoding='utf-8') for f in additions.get(name,[])]
    return '\n\n'.join([*sections,text])
