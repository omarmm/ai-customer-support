# 06 — تطور المشروع من البداية إلى الآن

## 1. خط الزمن المؤكد

بدأ المستودع في **26 سبتمبر 2026**. والتوثيق التالي يفصل بين ترتيب التطور الهندسي والتواريخ التي يمكن إثباتها من سجل المستودع والمواصفات.

~~~mermaid
timeline
    title AI Customer Support — milestones
    2026-09-26 : Repository created
    2026-10-23 : Embedding / tokenizer decision documented
    2026-11-03 : Vector storage specification approved
    2026-11-14 : Query embedding operation T280 completed in project-state record
    2026-12-17 : Context attribution, Tools, Agent and Workflow specifications recorded as approved
    2026-12-20 : Knowledge upload / replace / indexing progress UI merged in PR #32
    2026-12-20 : Policy-grounding limitation recorded in open PR #33
~~~

التواريخ أعلاه milestones موثقة، وليست تواريخ بداية ونهاية لكل مرحلة. لا نستنتج تاريخ تنفيذ كل ملف من ترتيب الملفات الحالي.

## 2. كيف تطور النظام هندسيًا؟

~~~mermaid
flowchart TB
    F1["1. Foundation<br/>FastAPI, config, DB, Docker"] --> F2["2. Domain<br/>Customer, Order, Refund rules"]
    F2 --> F3["3. LLM service<br/>providers, schemas, retries, cost"]
    F3 --> F4["4. RAG<br/>ingestion, chunking, embeddings, Qdrant"]
    F4 --> F5["5. Tools<br/>validated, caller-aware capabilities"]
    F5 --> F6["6. Agent<br/>bounded loop and guardrails"]
    F6 --> F7["7. Workflow<br/>history, idempotency, confirmation"]
    F7 --> F8["8. Developer experience<br/>demo, terminal chat, knowledge UI"]
    F8 --> F9["9. Readiness work<br/>auth, observability, evals, load testing"]
~~~

هذا ترتيب تعليمي للتبعيات وفهم النظام. لا يعني أن كل مرحلة كانت PR واحدًا أو أن البنود المستقبلية في المرحلة الأخيرة أُنجزت.

## 3. ما الذي أضافه آخر تطوير واضح؟

PR #32 مدمج في `master` وأضاف Knowledge page محلية تدعم:

- Upload أو replace لمستندات `.md` و`.txt`.
- حذف مستند.
- تشغيل Indexing job واحدة في الوقت نفسه.
- عرض حالة مراحل ingest وchunk وembed وbuild وverify وactivate.
- متابعة التقدم من واجهة التطوير.

كما عالجت commits التابعة له مشكلة صلاحيات الملفات المرفوعة على Host mount، وحالة أن مستندًا يتغير أثناء عملية الفهرسة.

## 4. كيف نقرأ اختلاف الوثائق الحالية؟

| الملف | ما يقوله | طريقة التعامل |
|---|---|---|
| README | يصف تنفيذًا end-to-end، 1,300+ tests، Knowledge UI | ملخص المشروع الحالي، قارنه بالكود |
| docs/project-status.md | يلخص المنفذ والمفتوح، لكنه لا يعكس كل تفاصيل Knowledge UI الأخيرة | مرجع مفيد لكنه يحتاج تحديثًا |
| specs/project-state.md | يسجل T280 ومعلومات تاريخية طويلة | سجل تاريخي؛ موضعه الحالي لا يصف كامل master |
| specs/roadmap.md | يحتوي ترتيب phases وبعض عبارات pending verification | نية وخطة، لا تعتبرها إثبات حالة runtime |
| PR #33 | يوثق finding خاصًا باختراع policy answer | كان مفتوحًا وغير مدمج عند snapshot المرجع |

## 5. ما الذي نعرفه عن الحالة الحالية؟

بحسب README في commit المرجع:

- النظام يعمل كـ end-to-end prototype.
- المستخدم يستطيع المحادثة، والحصول على إجابات policy مع citations، وطلب Refund بعد التأكيد.
- هناك Ollama وClaude providers.
- هناك Knowledge UI محلية.
- README يذكر أكثر من 1,300 اختبارًا، وآخر regression موثق: 1,325 passed و14 skipped.

لكن لا ينبغي تحويل هذا إلى ادعاء جاهزية إنتاجية. انظر [التشغيل والاختبارات والجاهزية](07-running-testing-and-readiness.md) لفجوات المصادقة والتقييم والمراقبة والأداء.

## 6. ما الذي لم نفعله في هذا الدليل؟

لم نغيّر ترتيب commits، ولم نعد كتابة سجل التطوير داخل `specs/project-state.md`. التوثيق البصري طبقة شرح فوق المصدر، ولا يستبدل سجل القرارات أو المواصفات الأصلية.
