# 03 — RAG ودورة حياة المعرفة

RAG هنا ليس مجرد «نضع PDF بجانب الـ prompt». لدينا pipeline منفصلة لبناء الفهرس، ومسار آخر للبحث فيه أثناء المحادثة.

## 1. Build-time: تجهيز المستندات

~~~mermaid
flowchart LR
    DOC["Knowledge files<br/>.md / .txt"] --> ING["Ingestion<br/>discover + load"]
    ING --> CH["Chunking<br/>token-aware"]
    CH --> EMB["EmbeddingService<br/>Nomic embedding model"]
    EMB --> ID["Derive generation identity"]
    ID --> CREATE["Create immutable Qdrant collection"]
    CREATE --> UPSERT["Upsert vector points in batches"]
    UPSERT --> VERIFY["Verify count + config identity"]
    VERIFY --> ALIAS["Atomically activate alias"]
    ALIAS --> ACTIVE[("Qdrant active generation")]
~~~

ترتيب المراحل الفعلي في `app.rag.indexing.build_index`:

1. **Ingest:** اكتشاف المستندات وقراءتها. أي فشل في مستند يمنع بناء فهرس جزئي.
2. **Chunk:** تقسيم المحتوى إلى مقاطع صغيرة.
3. **Embed:** تحويل كل مقطع إلى Vector. لو فشل Batch أو غاب embedding لأحد المقاطع، لا يتم تفعيل الفهرس.
4. **Build:** إنشاء Generation جديدة ورفع النقاط إلى Qdrant.
5. **Verify:** مقارنة عدد النقاط والتأكد من هوية إعدادات الـ Embedding.
6. **Activate:** تغيير الـ alias إلى الـ Generation الجديدة ذريًا.

## 2. لماذا Chunking؟

الموديل لا يحتاج قراءة ملف سياسة كامل في كل مرة. نقسم النص إلى أجزاء متداخلة حتى نحافظ على شيء من السياق بين نهاية جزء وبداية الجزء التالي.

الإعدادات الموثقة في README:

- Chunk size: **500 tokens**.
- Overlap: **75 tokens**.
- Tokenizer: نسخة محلية مثبتة من tokenizer الخاص بـ `nomic-embed-text-v1.5`.
- Embedding dimension: **768**.

Overlap لا يعني تكرار الملف كله؛ بل تكرار جزء محدود بين المقاطع لتقليل ضياع المعنى عند حدود التقسيم.

## 3. ما هو Embedding؟

Embedding هو تمثيل رقمي للنص. بدل البحث عن نفس الكلمات حرفيًا، نحول السؤال والمقاطع إلى vectors ونبحث عن الأقرب دلاليًا.

مثال مبسط:

- سؤال العميل: «هل أقدر أرجع فلوسي؟»
- نص المستند: «Refund requests are accepted within 30 days.»

قد يكون المعنى متقاربًا حتى لو لم تتطابق الكلمات.

## 4. لماذا Qdrant Generations وAlias؟

~~~mermaid
flowchart TB
    OLD[("Generation A<br/>currently active")]
    NEW[("Generation B<br/>being built")]
    DOCS["Updated knowledge corpus"] --> BUILD["Build B independently"]
    BUILD --> CHECK["Verify B completely"]
    CHECK --> SWITCH["Atomic alias switch"]
    OLD -. "before switch" .-> ALIAS["knowledge_vectors_active"]
    NEW --> ALIAS
    ALIAS --> RET["New retrieval requests"]
~~~

كل Generation تمثل snapshot غير قابل للتعديل من chunks/configuration. هويتها مشتقة من إعدادات الـ embedding والتخزين ومجموعة chunk IDs. هذا يمنع خلط vectors من مساحات embedding مختلفة، ويسمح بالرجوع إلى Generation سابقة عبر إعادة توجيه الـ alias.

**مهم:** الرسم يوضح النتيجة المنطقية للـ alias قبل وبعد التفعيل؛ لا يعني أن الـ old collection تُحذف تلقائيًا عند كل إعادة فهرسة.

## 5. Request-time: البحث عن المعرفة

~~~mermaid
sequenceDiagram
    participant Agent
    participant Tool as search_policy tool
    participant Context as Context builder
    participant Retrieval as RetrievalService
    participant Embed as EmbeddingService
    participant Q as Qdrant

    Agent->>Tool: Search query
    Tool->>Retrieval: RetrievalRequest
    Retrieval->>Q: Read active generation snapshot
    Q-->>Retrieval: Generation + embedding identity
    Retrieval->>Embed: Embed query
    Embed-->>Retrieval: Query vector + config identity
    Retrieval->>Retrieval: Compare embedding identities
    Retrieval->>Q: Search pinned generation
    Q-->>Retrieval: Ranked candidates
    Retrieval->>Retrieval: Validate candidate contracts
    Retrieval-->>Context: RetrievalResult
    Context->>Context: Deduplicate + character budget + source tags
    Context-->>Agent: Context blocks + source attribution
    Agent-->>Agent: Model drafts answer with citation tags
~~~

### حدود تشغيل Retrieval

الإعدادات الافتراضية الموجودة في الكود:

| الحد | القيمة |
|---|---:|
| أقصى طول Query | 2,000 characters |
| Concurrent retrievals | 4 |
| Queue capacity | 16 |
| Overall deadline | 10 seconds |
| Embedding stage timeout | 5 seconds |
| Vector search timeout | 3 seconds |

تؤخذ Generation snapshot مرة واحدة للطلب، ثم يُبحث داخل نفس Generation بدل إعادة حل الـ alias في منتصف الطلب. Retrieval نفسه لا يعيد المحاولة؛ retry الخاص بالـ provider موجود في طبقة Embeddings.

## 6. Citations: ما الذي تثبته وما الذي لا تثبته؟

الـ Context Builder يضع tags مثل S1 وS2 على المقاطع، ثم يحول tags التي يعيدها الموديل إلى source attribution يتضمن اسم الملف والـ chunk offsets. أي citation غير معروف يتم إسقاطه وعدّه.

لكن هناك فرق مهم:

- **Citation resolution:** يثبت أن tag يشير إلى مقطع مسترجع فعلًا.
- **Semantic grounding:** يثبت أن محتوى المقطع يدعم الادعاء المكتوب في الإجابة.

الأول موجود. الثاني ليس مضمونًا بالكامل حتى الآن.

### Known limitation — اقرأها قبل اعتبار RAG مكتملًا

بعد دمج PR #32، كشف اختبار Knowledge UI عن حالة أجاب فيها `qwen3:8b` (`qwen-fast`) بسياسة Gift Cards غير موجودة في المستندات، وأحيانًا أرفق citation لمستند لا يدعم هذا الادعاء. PR #33 المفتوح وقت إعداد الدليل يسجل النتيجة في وثائق الحالة؛ لم يكن مدمجًا في commit المرجع.

الاستنتاج: لا تساوِ بين «إجابة بها citation» و«إجابة مثبتة المصدر». من الأعمال المهمة إضافة تقييم policy-grounding وربما backend verification مناسب، أو تجربة نموذج أقوى ثم قياسه. فحص وجود كلمات مفتاحية وحده قد يكون حلًا ناقصًا ولا يثبت entailment.

## 7. ملفات التنفيذ التي تتبعها

- `src/app/rag/ingestion/`
- `src/app/rag/chunking/`
- `src/app/rag/embeddings/`
- `src/app/rag/vector_storage/`
- `src/app/rag/indexing.py`
- `src/app/rag/retrieval/`
- `src/app/rag/context/builder.py`
- `src/app/tools/builtin.py` — أداة SearchPolicyTool
- `src/app/devtools/knowledge_admin.py` — إدارة الملفات وتشغيل indexing job
