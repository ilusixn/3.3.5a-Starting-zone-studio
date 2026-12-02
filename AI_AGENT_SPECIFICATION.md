# AI agent specification

Ten agents are named in the UI and in `ai_orch.py`. Their day-to-day work is the Python designer of the same name:

| Agent | Module | Output |
| --- | --- | --- |
| World Architect | `worlddesign.py` | Regions and roads on the height grid |
| Lore Architect | The brief you write | Quest text quotes that brief. Empty brief stays structural |
| Quest Designer | `quests.py` | The 1–10 chain |
| NPC and Population Designer | `population.py` | Role counts per settlement |
| Racial Appearance Director | `looks.py` | Dev Menu outfit strings |
| Enemy Ecology & Encounter Director | `ecology.py` | Territories, camps, patrols, pull warnings |
| Technical Engineer | `exporting.py` | SQL and structural map files |
| QA Director | `validate.py` | The twenty-three gates |
| World Quality Director | The same gates | Failures for stacked NPCs, guard-heavy villages, unbound enemies |
| Creative Consistency Director | `similarity.py` | Jaccard flag against other projects |

A model call is optional and explicit. It posts the agent's existing report and a trimmed brief. It does not replace the report. Keys are `anthropic` and `xai`, stored in `data/secrets.json` mode 0600. The API returns only `configured: true/false`.

Cost rows use $3 per million input tokens and $15 per million output tokens as a planning estimate. They are not a bill from either provider.

If no key is stored, the run endpoint returns an error that says the deterministic pass already happened. It does not invent a model paragraph.
