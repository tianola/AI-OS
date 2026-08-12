# **MASTER BUILD SPEC — Autonomous Multi-Agent AI OS**

## **0\. Mission**

Build a self-hosted, modular, production-minded **Autonomous Multi-Agent AI Operating System**.

The system must behave like an AI team/company rather than a chatbot.

The final system should be able to:

* accept a high-level human goal  
* understand and classify the goal  
* decide how difficult/complex it is  
* automatically choose between:  
  * one model  
  * a small multi-agent collaboration  
  * a full multi-agent workflow  
* create a plan  
* decompose the plan into tasks  
* assign tasks to specialized agents  
* execute tasks in parallel when possible  
* allow agents to collaborate through structured artifacts/messages  
* use tools  
* execute code in isolated sandboxes  
* inspect results  
* test/verify work  
* detect failures  
* retry or re-plan  
* have multiple agents review competing solutions  
* use a judge/final decision maker  
* persist state  
* persist memory  
* resume interrupted tasks after restart  
* schedule future and recurring tasks  
* continue working asynchronously  
* maintain multiple projects simultaneously  
* require human approval for sensitive/high-risk actions  
* use OmniRoute as the model/provider gateway  
* dynamically choose the best available model for each role/task  
* prefer free providers when possible  
* fall back automatically when a provider/model fails  
* remain modular so individual models, agents, tools and databases can be replaced later.

The system should be designed as infrastructure for a future general-purpose AI assistant/AI workforce.

---

# **1\. CRITICAL ENGINEERING RULES**

## **Rule 1 — Do NOT blindly build everything at once**

Before writing substantial code:

1. inspect the repository  
2. inspect the existing OmniRoute installation/configuration  
3. inspect the current OS/environment  
4. inspect available ports/services  
5. inspect existing Docker setup  
6. inspect existing databases  
7. inspect available model/provider configuration  
8. inspect whether any existing agent/orchestration code already exists  
9. inspect existing MCP/A2A integrations  
10. produce a concise architecture-discovery report.

Do not destroy or replace working infrastructure without a technical reason.

---

## **Rule 2 — Do not reinvent OmniRoute**

OmniRoute is the model/provider gateway.

Use it instead of building a second provider abstraction/routing system.

The system should treat OmniRoute as a replaceable infrastructure layer that currently provides capabilities such as:

* provider/model routing  
* auto routing  
* coding-oriented routing  
* smart routing  
* fallbacks  
* model combos  
* MCP  
* A2A  
* skills  
* agent-related APIs

Use the actual currently installed/documented capabilities rather than assuming undocumented behavior.

Before integrating, inspect the actual local OmniRoute API/endpoints/configuration.

Do not duplicate OmniRoute functionality unless the duplication is necessary for orchestration logic.

---

# **2\. TARGET ARCHITECTURE**

Build the system around these layers:

                   HUMAN  
                      |  
                      v  
               \+--------------+  
               |  AI DIRECTOR |  
               \+------+-------+  
                      |  
                      v  
               \+--------------+  
               | ORCHESTRATOR |  
               |  LangGraph   |  
               \+------+-------+  
                      |  
            \+---------+---------+  
            |         |         |  
            v         v         v  
       RESEARCHER   CODER    ANALYST  
            |         |         |  
            \+---------+---------+  
                      |  
                      v  
                  REVIEWERS  
                      |  
                      v  
                    JUDGE  
                      |  
                \+-----+-----+  
                |           |  
              PASS         FAIL  
                |           |  
                v           v  
             EXECUTE      REPLAN  
                |           |  
                \+-----+-----+  
                      |  
                      v  
                   MEMORY  
                      |  
                      v  
                  SCHEDULER  
                      |  
                      v  
                 NEXT TASK

Underlying model layer:

                   ORCHESTRATOR  
                          |  
                          v  
                      OMNIROUTE  
                          |  
          \+---------------+---------------+  
          |               |               |  
          v               v               v  
        Claude           GPT            Qwen  
        Gemini           etc.         local/free

Do not bind a role permanently to a model.

A role is independent from the model.

Example:

role \= coder  
difficulty \= 8  
quality \= high  
cost\_policy \= free-first

The routing layer decides the actual model.

---

# **3\. CORE DESIGN PRINCIPLE**

Use:

ROLE \!= MODEL

Examples:

Director  
Researcher  
Architect  
Coder  
Tester  
Reviewer  
Analyst  
Security Reviewer  
Writer  
Judge  
Operator

These are logical capabilities.

The actual model behind them may change dynamically.

The system should support:

Coder \-\> model A  
Coder \-\> model B  
Coder \-\> model C

without code changes.

---

# **4\. ADAPTIVE INTELLIGENCE**

Implement an adaptive task classifier.

Before execution, classify:

* complexity  
* domain  
* required tools  
* risk  
* expected token usage  
* verification requirement  
* whether multiple viewpoints are valuable  
* whether code execution is needed  
* whether human approval is required.

Initial execution tiers:

### **Tier 0 — trivial**

One model.

Examples:

* definitions  
* basic explanations  
* simple transformations  
* simple arithmetic

### **Tier 1 — normal**

One agent \+ lightweight verification.

### **Tier 2 — complex**

Two or three agents \+ reviewer.

### **Tier 3 — serious**

Architect \+ specialist agents \+ reviewer \+ judge.

### **Tier 4 — autonomous project**

Full team:

Director  
Architect  
Researcher  
Specialists  
Coder  
Tester  
Security Reviewer  
Judge  
Executor

Do not run a large team for simple tasks.

---

# **5\. DIRECTOR**

Implement a central Director/Supervisor.

Responsibilities:

* understand user objective  
* maintain high-level goal  
* classify task  
* determine execution tier  
* create task graph  
* create dependencies  
* assign agents  
* decide parallel vs sequential execution  
* monitor task progress  
* detect failures  
* trigger replanning  
* decide when enough evidence exists  
* trigger reviewer/judge  
* decide whether human approval is needed  
* finalize the result  
* create follow-up tasks  
* schedule recurring work  
* persist important decisions.

The Director must NOT perform every task itself.

It is primarily an orchestrator.

---

# **6\. TASK GRAPH**

Every serious objective must become an explicit task graph.

Example:

Goal  
 |  
 \+-- Research  
 |  
 \+-- Architecture  
 |     |  
 |     \+-- Database design  
 |     \+-- API design  
 |  
 \+-- Implementation  
 |     |  
 |     \+-- Backend  
 |     \+-- Frontend  
 |  
 \+-- Testing  
 |  
 \+-- Security review  
 |  
 \+-- Deployment

Tasks must support:

* id  
* parent task  
* dependencies  
* status  
* priority  
* assigned role  
* assigned agent run  
* input artifacts  
* output artifacts  
* retry count  
* timeout  
* token budget  
* tool budget  
* failure reason  
* verification state.

---

# **7\. SHARED STATE**

Create a canonical task/project state.

At minimum:

{  
  "goal": "...",  
  "project\_id": "...",  
  "requirements": \[\],  
  "plan": \[\],  
  "tasks": \[\],  
  "dependencies": \[\],  
  "artifacts": \[\],  
  "agent\_runs": \[\],  
  "reviews": \[\],  
  "decisions": \[\],  
  "test\_results": \[\],  
  "errors": \[\],  
  "status": "running"  
}

Agents should consume structured state rather than huge raw conversation histories.

Use artifact references whenever possible.

Do not pass unnecessary context between agents.

---

# **8\. AGENT COLLABORATION**

Agents should collaborate through structured outputs.

Example:

Architect  
   |  
   v  
architecture artifact  
   |  
   \+----\> Coder  
   |  
   \+----\> Security Reviewer

For difficult tasks, allow independent solutions:

Solution A  
Solution B  
Solution C

Then:

independent review  
        |  
        v  
cross-review  
        |  
        v  
judge

Do not create endless agent-to-agent conversations.

Each interaction must have a goal and completion criterion.

---

# **9\. REVIEWER VS JUDGE**

These are separate roles.

## **Reviewer**

Finds problems.

Examples:

* bugs  
* contradictions  
* security weaknesses  
* bad assumptions  
* missing requirements  
* performance problems  
* test failures.

## **Judge**

Chooses between candidate solutions.

The Judge should receive:

* original goal  
* requirements  
* candidate solutions  
* review results  
* tests  
* evidence  
* constraints.

The Judge outputs a structured decision:

{  
  "decision": "solution\_B",  
  "reason": "...",  
  "required\_changes": \[\],  
  "confidence": 0.0  
}

The system must prefer verified evidence over model confidence.

---

# **10\. CODING MODE**

Coding is a first-class workflow.

A coding task should be able to execute:

plan  
  |  
  v  
inspect repository  
  |  
  v  
modify files  
  |  
  v  
run tests  
  |  
  v  
inspect failures  
  |  
  v  
fix  
  |  
  v  
run tests again  
  |  
  v  
review  
  |  
  v  
judge  
  |  
  v  
finalize

Coding agents must have isolated workspaces/sandboxes.

Never give an autonomous agent unrestricted access to the host by default.

Use a sandbox strategy that supports:

* filesystem isolation  
* command execution  
* resource limits  
* timeout  
* network policy  
* cleanup  
* logs  
* artifact collection.

Design this similarly to an OpenHands-style coding execution environment, but do not copy its code or architecture blindly.

---

# **11\. VERIFICATION-FIRST DESIGN**

Never assume the agent is correct because the model says it is correct.

Every domain should have a verification strategy.

For code:

compile  
tests  
lint  
integration tests  
security checks

For research:

source collection  
source comparison  
contradiction check  
fact verification

For data:

schema validation  
calculation verification  
anomaly detection

For generated artifacts:

format validation  
content validation  
quality review

A task should only be marked `completed` when its completion criteria are satisfied.

---

# **12\. MEMORY ARCHITECTURE**

Implement three memory levels.

## **Short-term**

Current graph/run state.

## **Project memory**

Persistent project-specific knowledge:

* architecture  
* conventions  
* files  
* decisions  
* known issues  
* dependencies  
* previous task results.

## **Long-term memory**

Reusable knowledge:

* successful strategies  
* failed strategies  
* recurring patterns  
* useful facts  
* user-level preferences when explicitly appropriate  
* important historical decisions.

Use PostgreSQL as the canonical source of truth.

Use pgvector or equivalent only where semantic retrieval is useful.

Do not turn every message into a vector.

Store structured data structurally.

---

# **13\. DATABASE**

Use PostgreSQL.

Initial schema should cover:

users  
projects  
goals  
tasks  
task\_dependencies  
agent\_runs  
messages  
artifacts  
reviews  
decisions  
test\_results  
memories  
schedules  
tool\_calls  
permissions  
approvals  
audit\_log

Use migrations.

Do not store critical orchestration state only in process memory.

---

# **14\. ORCHESTRATION / DURABILITY**

Use LangGraph or an equivalent durable stateful graph runtime.

Requirements:

* checkpointing  
* resumability  
* retries  
* interruption handling  
* long-running workflows  
* human approval pauses  
* failure recovery.

If the machine restarts during:

Task 23

the system must be able to resume from the last safe checkpoint.

Do not rebuild the entire workflow from scratch.

---

# **15\. QUEUE \+ WORKERS**

Use Redis initially for task/job dispatch.

Architecture:

Director  
   |  
   v  
Task Queue  
   |  
   \+---- Worker: Research  
   \+---- Worker: Code  
   \+---- Worker: Test  
   \+---- Worker: Review  
   \+---- Worker: Browser

Workers should be stateless where practical.

Persistent state stays in PostgreSQL.

---

# **16\. SCHEDULER**

Implement persistent scheduled tasks.

Examples:

run once  
run every hour  
run every day  
run every week  
run after event  
run after dependency  
run when condition becomes true

Do not keep scheduling only in memory.

A restart must not erase schedules.

---

# **17\. AUTONOMOUS MODE**

The system must support goals that continue across multiple sessions.

Example:

Goal:  
Build project X.

Director can create:

today's tasks

After completion:

store progress  
store blockers  
store decisions  
create next tasks

Next day:

load project state  
resume unfinished work  
create new tasks  
continue execution

Autonomy is task-driven, not an infinite loop.

---

# **18\. NO INFINITE AGENT LOOP**

Every execution must have limits.

Support:

max\_iterations  
max\_runtime  
max\_tool\_calls  
max\_tokens  
max\_retries  
max\_cost

A workflow must terminate with one of:

completed  
failed  
blocked  
waiting\_for\_human  
cancelled

Never let an agent recursively spawn agents forever.

---

# **19\. TOOL SYSTEM**

Build a unified tool abstraction.

Initial categories:

### **Web**

* search  
* open/fetch  
* browser

### **Filesystem**

* read  
* write  
* list  
* diff

### **Development**

* terminal  
* git  
* docker  
* tests

### **Data**

* database query  
* file parsing

### **Orchestration**

* create task  
* inspect task  
* spawn specialist  
* request review  
* request judge  
* schedule task.

Prefer MCP for interoperable external tools where practical.

Prefer existing OmniRoute MCP capabilities instead of recreating them.

---

# **20\. A2A**

Use A2A when true peer-agent communication is required.

Do not use A2A for every internal function call.

Use normal orchestrator state transitions for internal workflow operations where possible.

A2A should be useful when:

* a specialist is an independently addressable agent  
* external agents need to participate  
* future distributed agents are required.

---

# **21\. SECURITY / PERMISSIONS**

Implement explicit tool permissions.

Example:

Researcher:  
  web.search        ALLOW  
  web.open          ALLOW  
  filesystem.read   LIMITED  
  terminal          DENY

Coder:  
  filesystem.read   ALLOW  
  filesystem.write  ALLOW  
  terminal          ALLOW in sandbox  
  git               ALLOW  
  payments          DENY

Publisher:  
  draft              ALLOW  
  publish             REQUIRE\_APPROVAL

Sensitive actions require approval.

Examples:

* sending messages  
* publishing content  
* deleting important data  
* financial actions  
* crypto transactions  
* changing production infrastructure  
* destructive shell commands.

Create an approval system that pauses execution and resumes after approval.

---

# **22\. AUDITABILITY**

Every autonomous action must be traceable.

Log:

who/which agent  
what task  
which model  
which provider  
which tool  
what input  
what action  
what result  
what cost/usage data is available  
timestamp  
approval state

The user must be able to inspect why a final decision was made.

---

# **23\. MODEL STRATEGY**

Do not hard-code specific providers unless configuration requires it.

Use OmniRoute routing and model discovery.

Prefer:

1. free/available models when quality is sufficient  
2. best model for difficult reasoning  
3. coding-specialized routing for coding  
4. low-latency routing for trivial tasks  
5. fallbacks when providers fail.

The model selection system must remain configurable.

Never assume a specific provider/model will remain available forever.

---

# **24\. CONFIGURATION**

All important settings must be configurable through environment variables/config.

Examples:

OMNIROUTE\_BASE\_URL  
OMNIROUTE\_API\_KEY

DATABASE\_URL  
REDIS\_URL

DEFAULT\_MODEL  
CODING\_MODEL  
REVIEW\_MODEL  
JUDGE\_MODEL

MAX\_ITERATIONS  
MAX\_RUNTIME  
MAX\_TOOL\_CALLS  
MAX\_COST

AUTONOMY\_ENABLED  
REQUIRE\_APPROVAL\_FOR\_SENSITIVE\_ACTIONS

Never hardcode secrets.

Never commit API keys.

Create `.env.example`.

---

# **25\. API**

Create a clean FastAPI API.

Initial endpoints:

POST   /goals  
GET    /goals  
GET    /goals/{id}

POST   /tasks  
GET    /tasks  
GET    /tasks/{id}

POST   /runs  
GET    /runs/{id}

POST   /approvals/{id}/approve  
POST   /approvals/{id}/reject

GET    /projects/{id}/memory  
GET    /projects/{id}/artifacts

POST   /scheduler/jobs  
GET    /scheduler/jobs  
DELETE /scheduler/jobs/{id}

GET    /health  
GET    /metrics

Use OpenAPI.

---

# **26\. EVENT MODEL**

Design internal events.

Examples:

goal.created  
plan.created  
task.created  
task.started  
task.completed  
task.failed  
agent.started  
agent.completed  
review.completed  
judge.completed  
test.failed  
approval.required  
approval.granted  
workflow.paused  
workflow.resumed  
workflow.completed

This will make future UI/notifications much easier.

---

# **27\. OBSERVABILITY**

Add structured logging from the beginning.

Track:

* workflow state  
* task state  
* agent runs  
* failures  
* latency  
* token usage when available  
* provider failures  
* retries  
* tool usage  
* approvals.

Do not start with a giant observability stack.

Start with structured logs \+ database records \+ health endpoints.

---

# **28\. UI**

Do NOT make the web dashboard the first priority.

Backend/orchestration correctness comes first.

Later build a dashboard showing:

Goals  
Projects  
Running Tasks  
Agents  
Agent conversations  
Task graph  
Artifacts  
Reviews  
Judge decisions  
Memory  
Schedules  
Approvals  
Logs  
Provider/model status

A graphical live task graph would be especially useful.

---

# **29\. DOCKER**

Everything should be reproducible with Docker Compose.

Initial services:

ai-api  
worker  
scheduler  
postgres  
redis

OmniRoute should remain separate unless there is a clear benefit to containerizing it together.

The system must support local development without requiring paid cloud services.

---

# **30\. FREE-FIRST REQUIREMENT**

The design must work with $0 external API spending.

Do not make any paid API mandatory.

Use OmniRoute to access available free providers where possible.

Design cost controls anyway.

A user may later choose paid providers, but the architecture must not depend on them.

---

# **31\. PHASED IMPLEMENTATION**

Do not implement all phases in one uncontrolled change.

## **PHASE 0 — Discovery**

Inspect everything.

Deliver:

ARCHITECTURE\_DISCOVERY.md

Containing:

* current environment  
* current OmniRoute setup  
* existing code  
* ports  
* dependencies  
* risks  
* conflicts  
* proposed file structure  
* implementation plan.

Do not perform destructive changes.

---

## **PHASE 1 — Minimal Brain**

Implement only:

FastAPI  
PostgreSQL  
LangGraph  
OmniRoute integration  
Director  
basic task model  
basic state persistence

Goal:

user goal  
→ director  
→ plan  
→ one or more tasks  
→ model call via OmniRoute  
→ result  
→ persisted state

Acceptance test:

A goal survives a process restart.

---

## **PHASE 2 — Real Multi-Agent Collaboration**

Implement:

Researcher  
Architect  
Coder  
Reviewer  
Judge

Implement:

* structured agent outputs  
* shared artifacts  
* task dependencies  
* parallel tasks  
* reviews  
* judge decision.

Acceptance test:

Given a non-trivial problem, at least two independent agents can produce solutions and the Judge can choose one based on evidence.

---

## **PHASE 3 — Coding Sandbox**

Implement:

workspace  
terminal  
filesystem  
git  
tests  
sandbox

Acceptance test:

The system can take a coding task, modify a project, run tests, detect failures, fix them and report the final verified result.

---

## **PHASE 4 — Verification**

Implement domain verification pipelines.

Acceptance test:

The system cannot mark a coding task complete if mandatory tests fail.

---

## **PHASE 5 — Memory**

Implement:

short-term state  
project memory  
long-term memory  
retrieval

Acceptance test:

A task started later can reuse a documented decision made previously.

---

## **PHASE 6 — Scheduler \+ Workers**

Implement:

Redis  
workers  
persistent scheduler  
recurring tasks

Acceptance test:

Create a recurring job, restart the services, and confirm the schedule remains.

---

## **PHASE 7 — Autonomous Goals**

Implement:

high-level goal  
→ decomposition  
→ task graph  
→ execution  
→ review  
→ replanning  
→ continued progress

Acceptance test:

A multi-step project continues after one task fails and after a system restart.

---

## **PHASE 8 — Permissions \+ Human Approval**

Implement:

* tool permissions  
* approval gates  
* audit log  
* pause/resume.

Acceptance test:

A sensitive action cannot execute without explicit approval.

---

## **PHASE 9 — Dashboard**

Only after backend stability:

* task graph  
* agent activity  
* logs  
* memory  
* approvals  
* schedules  
* provider/model telemetry.

---

# **32\. TESTING REQUIREMENTS**

Every phase must include automated tests.

Required categories:

unit tests  
integration tests  
workflow tests  
failure/retry tests  
restart/resume tests  
permission tests  
tool tests  
database migration tests

Include at least one end-to-end test for each major capability.

---

# **33\. FAILURE HANDLING**

The system must gracefully handle:

provider unavailable  
rate limit  
timeout  
malformed model output  
tool failure  
sandbox crash  
database temporary failure  
worker crash  
agent disagreement  
test failure  
partial task completion

Use:

retry  
fallback  
replan  
human approval  
failure state

rather than crashing the entire system.

---

# **34\. STRUCTURED AGENT OUTPUT**

Do not rely entirely on free-form text.

Define Pydantic schemas for:

Plan  
Task  
TaskResult  
AgentResult  
Review  
Decision  
TestResult  
ToolCall  
ApprovalRequest  
MemoryRecord  
Schedule

Validate model-generated structured outputs.

Invalid outputs should trigger repair/retry logic.

---

# **35\. IMPORTANT ANTI-PATTERNS**

Do NOT:

* create endless agent conversations  
* run every agent for every task  
* hard-code one model per role  
* duplicate OmniRoute routing  
* store all state only in chat history  
* store all memory as vectors  
* give agents unrestricted host access  
* make autonomous financial actions  
* create an infinite loop  
* couple orchestration to a single provider  
* hard-code API keys  
* build a UI before the backend works  
* add unnecessary frameworks  
* introduce microservice complexity prematurely.

---

# **36\. ARCHITECTURAL PREFERENCE**

Prefer a modular monolith initially.

One codebase can contain:

director  
orchestrator  
agents  
tools  
memory  
scheduler  
workers  
api

Split into more services only when justified.

Do not create 20 microservices.

---

# **37\. PROJECT STRUCTURE**

Propose and then implement a clean structure similar to:

ai-os/  
├── app/  
│   ├── api/  
│   ├── director/  
│   ├── orchestrator/  
│   ├── agents/  
│   │   ├── base/  
│   │   ├── researcher/  
│   │   ├── architect/  
│   │   ├── coder/  
│   │   ├── tester/  
│   │   ├── reviewer/  
│   │   ├── analyst/  
│   │   └── judge/  
│   ├── tools/  
│   ├── memory/  
│   ├── scheduler/  
│   ├── workers/  
│   ├── models/  
│   ├── security/  
│   ├── events/  
│   └── config/  
│  
├── tests/  
├── migrations/  
├── docker/  
├── scripts/  
├── docs/  
├── docker-compose.yml  
├── .env.example  
├── pyproject.toml  
└── README.md

Adjust the structure if repository inspection shows a better fit.

Do not blindly follow this exact tree.

---

# **38\. DOCUMENTATION**

Create and maintain:

README.md  
docs/ARCHITECTURE.md  
docs/AGENTS.md  
docs/TOOLS.md  
docs/MEMORY.md  
docs/SECURITY.md  
docs/AUTONOMY.md  
docs/DEVELOPMENT.md  
docs/OPERATIONS.md

Document architectural decisions.

---

# **39\. DEVELOPMENT LOOP FOR CLINE**

For every implementation phase:

1. inspect  
2. explain intended changes briefly  
3. implement  
4. run formatting/lint  
5. run tests  
6. inspect failures  
7. fix  
8. run tests again  
9. update documentation  
10. report exactly what changed  
11. do not move to the next major phase if the current phase is broken.

Do not hide failures.

Do not declare success without verification.

---

# **40\. FIRST ACTION — DO THIS NOW**

Before implementing the system:

### **Step A**

Inspect the current workspace/repository thoroughly.

### **Step B**

Determine:

* OS  
* Python version  
* Node version  
* package managers  
* Docker availability  
* existing services  
* existing OmniRoute installation  
* OmniRoute endpoint  
* current OmniRoute health  
* configured providers/models  
* existing MCP/A2A availability  
* currently running ports  
* existing database  
* existing Cline configuration if relevant.

### **Step C**

Read the currently installed/local OmniRoute documentation and repository code where needed.

Do not rely only on memory or stale assumptions.

### **Step D**

Write:

ARCHITECTURE\_DISCOVERY.md

with:

Current State  
Existing Infrastructure  
What Can Be Reused  
What Must Be Built  
Potential Conflicts  
Security Risks  
Recommended Architecture  
Phase 1 Implementation Plan

### **Step E**

Only after discovery, begin PHASE 1\.

---

# **41\. SUCCESS CRITERIA FOR THE FIRST WORKING VERSION**

The first working version is successful only when this works end-to-end:

User:  
"Create a small Python project that solves X."

        ↓

Director  
        ↓

Complexity classification  
        ↓

Plan  
        ↓

Task graph  
        ↓

Coder  
        ↓

Sandbox  
        ↓

Files created  
        ↓

Tests executed  
        ↓  
    failures?  
      /   \\  
    yes   no  
     |     |  
    fix   review  
     |     |  
     \+---\>-+  
           ↓  
         Judge  
           ↓  
       Final result  
           ↓  
     Persist project state

And after restarting the system:

project state  
      ↓  
resume  
      ↓  
continue work

That is the minimum proof that the architecture is working.

---

# **42\. LONG-TERM VISION**

The final platform should be capable of evolving toward:

                 AI OPERATING SYSTEM  
                          |  
                 \+--------+--------+  
                 |                 |  
              PERSONAL          WORK  
                 |                 |  
          \+------+------+    \+-----+------+  
          |      |      |    |     |      |  
        tasks   research coding business automation  
          |      |      |    |     |      |  
          \+------+------+----+-----+------+  
                         |  
                    AI DIRECTOR  
                         |  
                    AGENT NETWORK  
                         |  
                    TOOL NETWORK  
                         |  
                    MEMORY  
                         |  
                    SCHEDULER  
                         |  
                  CONTINUOUS WORK

The long-term goal is not "many chatbots".

The goal is:

**A reliable autonomous AI system that can plan, collaborate, execute, verify, remember, learn from outcomes, and continue working toward user-defined goals — while remaining controllable, auditable and replaceable at every layer.**

---

# **43\. FINAL INSTRUCTION TO CLINE**

Do not rush.

Do not make assumptions when the repository can answer the question.

Do not rewrite working infrastructure unnecessarily.

Do not install a framework merely because it is mentioned in this specification; verify whether it is actually needed.

Prefer simple, testable architecture.

Reuse existing OmniRoute capabilities whenever they satisfy the requirement.

Build the system incrementally.

At every phase, leave the project in a working state.

Start with:

**PHASE 0 — DISCOVERY**

and do not skip it.

# **44\. PERSISTENT CLINE MEMORY / CONTINUATION PROTOCOL**

Cline has a limited context window. Do NOT rely on conversation history or automatic context compaction as the project's permanent memory.

The repository itself must contain the persistent memory required to continue development correctly.

## **Required memory files**

Create and maintain:

.cline/  
├── PROJECT\_CONTEXT.md  
├── CURRENT\_STATE.md  
├── TODO.md  
├── DECISIONS.md  
├── ARCHITECTURE.md  
├── ACTIVE\_TASK.md  
├── CHANGELOG.md  
└── HANDOFF.md

If the repository already has an equivalent `.cline` or project-memory mechanism, reuse it rather than duplicating it.

---

## **PROJECT\_CONTEXT.md**

This is the permanent high-level memory of the project.

It must contain:

* what this project is  
* the ultimate goal  
* the architecture  
* major components  
* important constraints  
* important technologies  
* what OmniRoute is responsible for  
* what the AI OS is responsible for  
* what must NOT be rebuilt  
* current major phase  
* important operational instructions.

Keep this document concise enough to read at the beginning of a new session.

---

## **CURRENT\_STATE.md**

This is the current truth about the implementation.

It must contain:

* current phase  
* completed milestones  
* currently working components  
* currently broken components  
* known bugs  
* current environment  
* services and ports  
* important configuration  
* latest successful test  
* next immediate action.

Update it whenever the implementation state materially changes.

---

## **TODO.md**

Maintain the active backlog.

Use:

NOW  
NEXT  
LATER  
BLOCKED  
DONE

Do not allow TODO.md to become an unmaintained random list.

When a task is completed, move it to DONE or remove it if it is no longer relevant.

---

## **DECISIONS.md**

Record important architectural decisions.

Format:

DATE:  
DECISION:  
REASON:  
ALTERNATIVES CONSIDERED:  
CONSEQUENCES:

Examples:

* why LangGraph was selected  
* why PostgreSQL is the source of truth  
* why OmniRoute remains the model gateway  
* why a specific tool protocol was chosen  
* why something was intentionally NOT implemented.

Never silently reverse an important architectural decision.

If a decision changes, document the change.

---

## **ARCHITECTURE.md**

Maintain the current actual architecture.

It should contain:

* component diagram  
* data flow  
* agent flow  
* task lifecycle  
* model routing flow  
* memory flow  
* tool flow  
* security/permission flow  
* scheduler flow.

This document must describe the implementation that actually exists, not the ideal future architecture.

When architecture changes, update this file.

---

## **ACTIVE\_TASK.md**

This is the most important short-term continuation file.

It must contain exactly:

CURRENT OBJECTIVE  
WHAT I AM DOING  
WHY I AM DOING IT  
FILES BEING MODIFIED  
LAST COMPLETED STEP  
CURRENT STEP  
NEXT STEP  
KNOWN PROBLEMS  
TEST STATUS

Keep it short.

At the end of every meaningful work session, update it.

---

## **CHANGELOG.md**

Record significant implementation changes.

Do not log every tiny edit.

Record things such as:

* new subsystem  
* architecture change  
* database migration  
* agent added/removed  
* provider integration  
* security change  
* major bug fix  
* completed milestone.

---

## **HANDOFF.md**

Before context becomes too large, or before ending a long implementation session, create/update HANDOFF.md with a concise continuation summary.

It must answer:

What is this project?  
What was I trying to accomplish?  
What did I change?  
What works?  
What does not work?  
What files matter?  
What was I testing?  
What failed?  
What should I do next?  
What must I NOT break?

A new Cline session must be able to read HANDOFF.md and continue without depending on the old chat.

---

# **45\. START-OF-SESSION PROTOCOL**

At the beginning of every new Cline session, BEFORE making code changes:

1. Read:

.cline/PROJECT\_CONTEXT.md  
.cline/CURRENT\_STATE.md  
.cline/TODO.md  
.cline/DECISIONS.md  
.cline/ARCHITECTURE.md  
.cline/ACTIVE\_TASK.md  
.cline/HANDOFF.md

2. Inspect git status.  
3. Inspect the relevant files/code for the current task.  
4. Determine whether the written state matches reality.  
5. If the documentation and code disagree, trust the actual code/system state and immediately update the documentation.  
6. Only then continue implementation.

Do not assume the previous conversation still exists.

---

# **46\. END-OF-SESSION PROTOCOL**

Before finishing a substantial task/session:

1. Run relevant tests.  
2. Record the result.  
3. Update CURRENT\_STATE.md.  
4. Update TODO.md.  
5. Update ACTIVE\_TASK.md.  
6. Update HANDOFF.md.  
7. Update ARCHITECTURE.md if architecture changed.  
8. Update DECISIONS.md if a significant decision was made.  
9. Update CHANGELOG.md for major changes.

The repository must always contain enough information for another Cline session to continue the work.

---

# **47\. CONTEXT COMPACTION SAFETY**

Automatic context compaction may occur.

Treat compaction as loss of conversational memory.

Never assume that information from earlier conversation remains available after compaction.

Before a long phase of implementation, write important information to the project-memory files.

Never keep critical decisions exclusively in chat.

Never keep the current implementation status exclusively in chat.

Never keep TODOs exclusively in chat.

---

# **48\. WORK SESSION DISCIPLINE**

Do not modify many unrelated systems in one context window.

Prefer:

one objective  
→ implement  
→ test  
→ document  
→ continue

When a task becomes too large, split it into explicit subtasks.

Do not silently expand scope.

---

# **49\. RECOVERY AFTER CONTEXT LOSS**

If context appears incomplete:

DO NOT guess.

Read the persistent project-memory files again.

Then inspect the current code and git status.

Reconstruct the current state from:

code  
\+  
git  
\+  
tests  
\+  
project-memory files

Only then continue.

The filesystem/repository is the durable memory of the project.

---

# **50\. MEMORY QUALITY RULE**

The project-memory files must remain:

* concise  
* factual  
* current  
* actionable  
* consistent with the implementation.

Do not fill them with generic explanations or enormous copied logs.

Do not continuously append instead of maintaining/updating the current truth.

The goal is to make these files useful after context compaction or a completely new Cline session.

---

# **51\. GIT SAFETY**

Before major architectural work:

* inspect git status  
* preserve existing changes  
* avoid destructive resets  
* create logical commits when appropriate  
* never discard user work without explicit instruction.

Use git history as an additional source of project context.

---

# **52\. FINAL PRIORITY**

When conversational memory conflicts with repository state:

actual running system  
\>  
actual source code  
\>  
tests  
\>  
git state  
\>  
persistent project documentation  
\>  
old conversation memory

Never continue based solely on an assumption from an earlier chat message.

The goal is that this project can survive:

* context compaction  
* Cline restart  
* machine restart  
* long development periods  
* model changes  
* developer handoff

without losing architectural continuity.

**53\. MILESTONE PROTOCOL**

The project must be developed through explicit, verifiable milestones.

A milestone is a meaningful completed capability, not a number of files changed.

Examples:

M1 — Repository discovery complete  
M2 — OmniRoute integration working  
M3 — Director \+ basic orchestration working  
M4 — Persistent task state working  
M5 — Multi-agent collaboration working  
M6 — Coding sandbox working  
M7 — Verification/review/judge working  
M8 — Persistent memory working  
M9 — Scheduler/workers working  
M10 — Autonomous long-running goals working  
M11 — Permissions/approval system working  
M12 — Dashboard/operations layer working

Do not declare a milestone complete merely because the code was written.

A milestone is complete only when its acceptance criteria pass.

---

## **MILESTONE CHECKLIST**

At the beginning of a milestone:

1. Create or update the milestone section in `TODO.md`.  
2. Define:  
   * objective  
   * scope  
   * acceptance criteria  
   * dependencies  
   * risks.  
3. Update `ACTIVE_TASK.md`.

During the milestone:

* keep scope controlled  
* run tests incrementally  
* update relevant documentation  
* record important architectural decisions  
* do not silently change requirements.

At the end of the milestone:

1. Run all relevant tests.  
2. Run the complete test suite when practical.  
3. Verify the actual running system.  
4. Inspect logs for hidden errors.  
5. Confirm the acceptance criteria explicitly.  
6. Update:  
   * `CURRENT_STATE.md`  
   * `TODO.md`  
   * `ACTIVE_TASK.md`  
   * `HANDOFF.md`  
   * `ARCHITECTURE.md` if needed  
   * `DECISIONS.md` if needed  
   * `CHANGELOG.md`  
7. Create a concise milestone report in:

docs/milestones/MILESTONE\_\<number\>.md

---

# **54\. MILESTONE REPORT FORMAT**

Every completed milestone should have:

\# Milestone \<number\> — \<name\>

\#\# Objective

\#\# What Was Built

\#\# Architecture Changes

\#\# Files/Components Added

\#\# Tests Run

\#\# Test Results

\#\# Acceptance Criteria

\- \[x\] ...  
\- \[x\] ...  
\- \[ \] ...

\#\# Known Limitations

\#\# Known Bugs

\#\# Important Decisions

\#\# Next Milestone

\#\# Recovery Notes

Keep the report concise and factual.

---

# **55\. MILESTONE GATE**

Do NOT start the next major milestone if:

* the current milestone has failing critical tests  
* the architecture is inconsistent  
* the system is left in a broken state  
* required migrations are incomplete  
* required documentation is missing  
* a critical security issue is unresolved.

If a non-critical issue remains, document it explicitly and decide whether it blocks the next milestone.

Do not hide technical debt.

---

# **56\. GIT MILESTONE CHECKPOINT**

After a successful major milestone:

1. verify `git status`  
2. review the diff  
3. ensure no secrets are present  
4. create a logical git commit when appropriate.

Recommended commit format:

milestone: \<short description\>

Examples:

milestone: add durable orchestration

milestone: add multi-agent collaboration

milestone: add coding sandbox

Do not create meaningless commits for every tiny change.

The goal is to make milestone checkpoints easy to identify and recover from.

---

# **57\. MILESTONE RECOVERY**

If development is interrupted, restarted, compacted, or handed to a new Cline session:

1. read the latest milestone report  
2. read `CURRENT_STATE.md`  
3. read `HANDOFF.md`  
4. inspect git status  
5. inspect the current code  
6. determine the last verified milestone  
7. continue from the first incomplete acceptance criterion.

Do NOT assume that the last attempted milestone was completed.

The last **verified** milestone is the authoritative progress checkpoint.

---

# **58\. MILESTONE COMPLETION FORMAT**

When reporting a completed milestone in chat, use:

MILESTONE: \<name\>  
STATUS: COMPLETE

Verified:  
\- ...  
\- ...  
\- ...

Tests:  
\- ...

Known issues:  
\- ...

Next:  
\- ...

Do not report "complete" until verification has actually passed.

---

# **59\. IMPORTANT — MILESTONE BEFORE CONTEXT COMPACTION**

If a major milestone is close to completion and context usage is becoming large:

Do NOT rush implementation merely to finish the milestone.

Instead:

1. save current state  
2. update `ACTIVE_TASK.md`  
3. update `HANDOFF.md`  
4. record unfinished work  
5. record exact next actions  
6. continue in a fresh context/session if necessary.

A clean handoff is more important than artificially finishing a milestone in one context window.

---

# **60\. PROJECT MEMORY \+ MILESTONES \= CONTINUOUS DEVELOPMENT**

The project must therefore have two layers of persistence:

### **Continuous memory**

.cline/  
├── PROJECT\_CONTEXT.md  
├── CURRENT\_STATE.md  
├── TODO.md  
├── DECISIONS.md  
├── ARCHITECTURE.md  
├── ACTIVE\_TASK.md  
├── CHANGELOG.md  
└── HANDOFF.md

### **Verified progress**

docs/milestones/  
├── MILESTONE\_01.md  
├── MILESTONE\_02.md  
├── MILESTONE\_03.md  
└── ...

The combination of these systems must make the project resilient to:

* context compaction  
* Cline restart  
* model changes  
* long development sessions  
* machine restart  
* failed experiments  
* partial implementation  
* developer handoff.

