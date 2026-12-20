# 01 — الصورة الكبيرة للنظام

## 1. ما المنتج الذي نبنيه؟

هذا المشروع Backend لدعم العملاء يفهم رسالة العميل باللغة الطبيعية، ويستطيع أن:

- يجيب عن أسئلة السياسات اعتمادًا على مستندات معرفة.
- يستعلم عن ملف العميل وطلباته من خلال أدوات محددة.
- يقترح إجراءً مثل طلب Refund.
- يطلب تأكيد العميل قبل أي كتابة حساسة.
- يترك التفويض وقواعد البيزنس وتغيير البيانات للـ Backend.

ليس الهدف إنشاء Chatbot يكتب إجابات فقط، ولا Agent مستقل يتحكم في قاعدة البيانات.

## 2. خريطة المكونات

~~~mermaid
flowchart TB
    C["Customer / Demo Client"] --> API["FastAPI HTTP API"]
    API --> AUTH["Bearer token verification"]
    AUTH --> WF["SupportWorkflow"]
    WF --> MSG[("PostgreSQL: messages and pending actions")]
    WF --> AG["SupportAgent"]

    subgraph AI["AI-assisted decision support"]
        AG <--> LLM["LLMService"]
        LLM --> P["Provider Factory"]
        P --> O["Ollama provider"]
        P --> CL["Claude provider"]
        AG --> TR["ToolRegistry"]
        TR --> OT["Order / Profile tools"]
        TR --> PT["Policy search tool"]
        PT --> RET["RetrievalService"]
        RET --> EMB["EmbeddingService"]
        RET --> Q[("Qdrant active generation")]
    end

    subgraph TRUST["Deterministic trust boundary"]
        TR --> RF["RequestRefundTool"]
        RF --> DS["RefundService"]
        DS --> DB[("PostgreSQL: customers, orders, refunds")]
        WF --> GATE["Single-use confirmation gate"]
        GATE --> TR
    end

    WF --> API
    API --> C
~~~

**قراءة الرسم:** الـ Workflow ينسق المحادثة، والـ Agent يقرر أي خطوة يقترحها الموديل، والـ Tools تنفذ عمليات محدودة. عملية Refund تمر عبر Confirmation Gate ثم RefundService قبل كتابة سجلها.

## 3. النظام له مساران رئيسيان

~~~mermaid
flowchart LR
    subgraph BUILD["A. Knowledge build-time path"]
      DOC["Policy documents"] --> ING["Ingestion"]
      ING --> CH["Chunking"]
      CH --> E["Embeddings"]
      E --> IDX["Build and verify generation"]
      IDX --> Q[("Qdrant")]
    end
    subgraph SERVE["B. Customer request-time path"]
      USER["Customer message"] --> API["API and workflow"]
      API --> AG["Agent"]
      AG --> R["Retrieve relevant chunks"]
      R --> CTX["Context and citations"]
      CTX --> AG
      AG --> TOOLS["Customer tools"]
      TOOLS --> PG[("PostgreSQL")]
      AG --> ANSWER["Customer response"]
    end
~~~

- **Build-time:** نجهز مستندات الشركة مرة عند إضافتها أو تعديلها، ونبني نسخة فهرس جديدة.
- **Request-time:** نستخدم الفهرس النشط للبحث عن أجزاء مناسبة لسؤال العميل، ثم نضيفها للسياق الذي يراه الموديل.

## 4. مسؤولية كل طبقة

| الطبقة | المسؤولية | أمثلة من الكود |
|---|---|---|
| API | HTTP، التحقق من المدخلات، المصادقة | `api/support.py` |
| Workflow | التاريخ، منع التكرار، بوابة التأكيد | `workflow/support.py` |
| Agent | حلقة الموديل واختيار الأدوات وحدود التشغيل | `agent/agent.py` |
| Tools | واجهات عمليات محددة ومتحقق من مدخلاتها | `tools/base.py`, `tools/builtin.py` |
| Domain | قواعد الطلبات والاسترداد | `domain/services/refund_service.py` |
| LLM | مزودات النماذج والمخرجات والأخطاء والتكلفة | `llm/` |
| RAG | ingestion وchunking وembeddings وretrieval | `rag/` |
| Infrastructure | جلسات واتصال قاعدة البيانات | `infrastructure/database/` |

## 5. أين تعيش الخدمات وقت التطوير؟

~~~mermaid
flowchart TB
    API["api container<br/>FastAPI :8000"] --> PG["postgres container<br/>PostgreSQL :5432"]
    API --> Q["qdrant container<br/>HTTP :6333 / gRPC :6334"]
    API --> O["Ollama on host<br/>host.docker.internal:11434"]
    API --> CL["Claude API<br/>external, when configured"]
    VOL1[("postgres_data volume")] --- PG
    VOL2[("qdrant_data volume")] --- Q
~~~

ملحوظات:

- Compose يشغل API وPostgreSQL وQdrant.
- Ollama في إعداد Compose الحالي على الجهاز المضيف، وليس خدمة داخل Compose.
- Claude مزود خارجي يحتاج API key منفصلًا عند استخدامه.
- صفحات Demo وKnowledge وواجهات تغيير الموديل وإدارة المعرفة مرتبطة بمسارات التطوير المحلية، وليست بديلًا عن واجهة منتج إنتاجية.

## 6. أهم حد فاصل في التصميم

**AI-assisted لا يعني AI-authorized.**

الموديل يستطيع اقتراح `request_refund`، لكنه لا يستطيع تمرير `allow_write=True` لنفسه. الـ Workflow هو من يستهلك confirmation token ثم يستدعي الـ Tool في مسار التأكيد. وداخل التنفيذ توجد قواعد RefundService وقفل قاعدة البيانات.

مصادر للتوسع:

- `src/app/main.py`
- `src/app/api/support.py`
- `src/app/workflow/support.py`
- `src/app/agent/agent.py`
- `src/app/tools/builtin.py`
- `src/app/domain/services/refund_service.py`
