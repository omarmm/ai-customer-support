# 08 — جولة داخل الكود: من أين أبدأ؟

هذه خريطة قراءة مقترحة. اقرأ كل مسؤولية ثم افتح ملف التنفيذ؛ لا تبدأ بفتح كل ملفات المشروع دفعة واحدة.

## 1. مسار رسالة العميل

~~~mermaid
flowchart TD
    M["main.py"] --> API["api/support.py"]
    API --> W["workflow/support.py"]
    W --> A["agent/agent.py"]
    A --> T["tools/base.py + tools/builtin.py"]
    T --> D["domain/services/refund_service.py"]
    A --> L["llm/services/llm_service.py"]
    L --> P["llm/providers/"]
    T --> R["rag/retrieval + rag/context"]
~~~

| ابدأ بالملف | اسأل نفسك |
|---|---|
| `src/app/main.py` | أين يتم إنشاء الخدمات وربطها عند startup؟ |
| `src/app/api/support.py` | كيف يتحول HTTP request إلى InboundMessage؟ |
| `src/app/workflow/support.py` | أين تحفظ الرسائل وكيف تعمل confirmation gate؟ |
| `src/app/agent/agent.py` | كيف يقرأ Action من الموديل ويقرر الخطوة التالية؟ |
| `src/app/tools/base.py` | كيف يتم تسجيل الأدوات والتحقق منها؟ |
| `src/app/tools/builtin.py` | ما الذي تنفذه الأدوات الحقيقية؟ |
| `src/app/domain/services/refund_service.py` | أين توجد قواعد Refund النهائية؟ |

## 2. مسار بناء المعرفة والبحث

~~~mermaid
flowchart TD
    ADMIN["devtools/knowledge_admin.py"] --> INDEX["rag/indexing.py"]
    INDEX --> ING["rag/ingestion/"]
    INDEX --> CH["rag/chunking/"]
    INDEX --> EMB["rag/embeddings/"]
    INDEX --> VS["rag/vector_storage/"]
    TOOL["tools/builtin.py: SearchPolicyTool"] --> RET["rag/retrieval/"]
    RET --> EMB2["rag/embeddings/"]
    RET --> VS2["rag/vector_storage/"]
    RET --> CTX["rag/context/builder.py"]
    CTX --> AG["agent/agent.py"]
~~~

| الملف / المجلد | ما يجب أن تفهمه |
|---|---|
| `devtools/knowledge_admin.py` | حفظ الملفات وتشغيل job وعرض progress |
| `rag/indexing.py` | orchestration لمراحل بناء generation |
| `rag/ingestion/` | اكتشاف الملفات وقراءتها |
| `rag/chunking/` | chunk contracts والتقسيم والـ tokenizer |
| `rag/embeddings/` | provider contract وإنتاج document/query embeddings |
| `rag/vector_storage/` | contracts وQdrant adapter وgeneration lifecycle |
| `rag/retrieval/` | snapshot وadmission والـ deadlines والبحث |
| `rag/context/builder.py` | بناء السياق وربط citation tags بالمصادر |

## 3. مسار مزود النموذج

- `llm/contracts.py`: request/response contracts.
- `llm/services/llm_service.py`: orchestration العامة، retry/error mapping، التكلفة.
- `llm/providers/base.py`: provider interface.
- `llm/providers/factory.py`: اختيار provider من الإعدادات.
- `llm/providers/ollama.py` و`claude.py`: تفاصيل المزودين.
- `llm/structured_output.py`: قواعد المخرجات المنظمة.
- `llm/prompt_management.py` و`llm/prompts/`: إدارة نصوص prompts.

## 4. مسار البيانات والاختبارات

- `domain/models/`: SQLAlchemy models.
- `infrastructure/database/`: engine/session/base.
- `migrations/`: تاريخ تغييرات قاعدة البيانات.
- `tests/agent/`, `tests/workflow/`, `tests/tools/`, `tests/rag/`, `tests/llm/`: اختبارات الوحدات والتكامل والسلوك.
- `.github/workflows/ci.yml`: CI workflow.

## 5. تمرين قراءة مقترح

خذ سيناريو «Refund لآخر Order» ونفذه ذهنيًا بدون تشغيل التطبيق:

1. ابدأ من endpoint ثم حدد أين تأتي هوية العميل.
2. تتبع InboundMessage إلى SupportWorkflow.
3. افتح Agent loop وحدد الفرق بين tool action وfinal action.
4. تتبع `request_refund` حتى preflight، وتأكد أنه لا يكتب.
5. تتبع confirmation token حتى claim.
6. افتح RefundService وحدد أين يحصل lock وأين يتم insert.
7. اشرح لماذا الحالة `requested` لا تعني `processed`.

بعدها كرر التمرين مع سؤال Policy لتتبع SearchPolicyTool ثم Retrieval ثم Context Builder ثم citation resolution.
