# 07 — التشغيل والاختبارات والجاهزية

## 1. بيئة التطوير

~~~mermaid
flowchart LR
    DEV["Developer / browser / terminal"] --> API["FastAPI app container"]
    API --> PG["PostgreSQL 17"]
    API --> Q["Qdrant"]
    API --> O["Ollama on host"]
    API --> CLAUDE["Claude API (optional)"]
    API --> KNOW["Local knowledge directory"]
    PG --- PERSIST1[("postgres_data")]
    Q --- PERSIST2[("qdrant_data")]
~~~

في Docker Compose:

- API على port 8000.
- PostgreSQL 17 على port 5432.
- Qdrant HTTP على 6333 وgRPC على 6334.
- Ollama يتم الوصول إليه من داخل الـ API عبر `host.docker.internal:11434`.
- البيانات المستمرة لقاعدة البيانات وQdrant في named volumes.

## 2. تشغيل المشروع

الطريقة الموثقة والأسهل هي:

~~~bash
scripts/dev-up.sh
~~~

السكريبت يجهز قيم البيئة الناقصة، يبني ويشغل الخدمات، ينفذ migrations وseed، ويبني Knowledge Index ثم يعرض رابط الـ demo. راجع `docs/run-and-verify.md` قبل تنفيذ أوامر يدوية أو تغيير ملف البيئة.

للاستخدام اليدوي، راجع نفس الملف؛ لا تنسَ أن `.env.example` يترك بعض قيم الاتصال فارغة عمدًا.

## 3. ماذا نختبر؟

| نوع الاختبار | ما الذي يثبته؟ | أمثلة |
|---|---|---|
| Unit | صحة وظيفة منفردة وعقودها | chunking, schemas, retry policies |
| Integration | تعاون المكونات مع DB أو Qdrant | vector storage, database rules |
| Workflow | رحلة المحادثة والتأكيد | proposal, confirmation, replay |
| Agent scenario evaluation | سلوك حالات محددة مع نموذج/بديل | write gate, ownership, injection |
| Retrieval evaluation | جودة ترتيب نتائج البحث | Recall@k, MRR, nDCG |
| Live provider tests | توافق فعلي مع مزود خارجي أو محلي | Ollama / Qdrant opt-in |

الاختبارات لا تثبت تلقائيًا جودة تجربة الإنتاج أو دقة كل إجابة. مجموعة بيانات التقييم الحالية موصوفة بأنها starter set وليست ground truth مستقلة.

## 4. أرقام الاختبارات — مع سياقها

README عند snapshot المرجع يعرض:

- **1,300+ tests**.
- آخر regression موثق من المالك: **1,325 passed, 14 skipped**.
- اختبارات Qdrant integration الموثقة: **290 passed**.

هذه أرقام مذكورة في README، وليست تشغيلًا جديدًا أجري أثناء إنشاء هذا الدليل. الاختبارات التي تعتمد على Ollama أو Qdrant live قد تكون opt-in أو مشروطة بالبيئة.

## 5. مصفوفة الجاهزية

| المجال | الحالة في التوثيق الحالي | التفسير |
|---|---|---|
| API + DB + migrations + Compose | Implemented | أساس التشغيل موجود |
| Domain refund rules | Implemented | قواعد deterministic مع DB locking |
| Ollama + Claude adapters | Implemented / Claude live validation needs evidence | الكود يدعم المزودين، لكن المقارنة الحية ليست مكتملة |
| RAG pipeline | Implemented | ingestion إلى retrieval موجود |
| Retrieval evaluation | Starter dataset | يحتاج بيانات حقيقية وتصنيفات بشرية |
| Agent scenarios | Starter scenarios | مفيد كحاجز regression وليس تقييمًا واسعًا |
| Knowledge UI | Merged, local-only | إدارة محلية للملفات والفهرسة |
| Production authentication | Open | HMAC dev token ليس Identity Provider إنتاجيًا |
| Metrics / rate limiting / structured production logging | Open | لا تدّعِ Observability إنتاجية مكتملة |
| Load testing | Open | حدود التزامن منطقية لكنها غير مثبتة باختبار حمل |
| OpenAI provider | Optional / Open | لا تعتبره منفذًا |

## 6. Known risks to understand

1. **Policy grounding:** citation tag قد يشير إلى chunk حقيقي دون أن يكون النص دليلًا كافيًا على الادعاء. يوجد finding موثق في PR #33 غير المدمج عند snapshot المرجع.
2. **Authentication:** آلية التوكن الحالية مخصصة للتطوير المحلي، وليست نظام تسجيل دخول إنتاجيًا.
3. **Evaluation bias:** corpus ومجموعة أسئلة التقييم التجريبية تم إعدادها معًا؛ لذلك نتائجها smoke/regression signal وليست قياسًا مستقلًا.
4. **Performance:** حدود retrieval والـ agent موجودة، لكن load test غير مكتمل.
5. **Provider comparison:** README يسجل مقارنة صغيرة بين إعدادَي Qwen، ولا يعرض بعد مقارنة كاملة مع Claude.

## 7. ما معنى «Production-ready» هنا؟

لا تستخدم العبارة بمعنى أن التطبيق جاهز لاستقبال عملاء حقيقيين. الوصف الأدق: **production-oriented working prototype** — تصميم وتجارب تتعامل مع بعض مشاكل الإنتاج بجدية، لكن ما زالت هناك فجوات تشغيل وأمان وتقييم يجب إغلاقها قبل نشر حقيقي.

مصدر التفاصيل التشغيلية: `docs/run-and-verify.md`, `docs/project-status.md`, README و`docker-compose.yml`.
