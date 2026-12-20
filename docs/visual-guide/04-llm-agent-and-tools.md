# 04 — LLM وAgent وTools

## 1. لماذا لا يتصل الـ Agent بالموديل مباشرة؟

نريد تغيير مزود النموذج دون أن تتغير قواعد الـ Agent أو الـ Domain. لذلك التطبيق يعتمد على contract موحد اسمه `LLMProvider`، وتُبنى النسخة الفعلية من خلال factory.

~~~mermaid
flowchart TB
    AG["SupportAgent"] --> SVC["LLMService"]
    SVC --> RETRY["Retry policy + error normalization"]
    SVC --> COST["Token usage + cost calculation"]
    SVC --> FACTORY["Provider factory"]
    FACTORY --> O["OllamaProvider"]
    FACTORY --> C["ClaudeProvider"]
    O --> Q["Qwen / Ollama model"]
    C --> A["Claude API models"]
~~~

الموجود في الكود الحالي:

- Ollama provider للاستخدام المحلي.
- Claude provider للاتصال الخارجي عند تهيئة المفتاح.
- Retry محدود للأخطاء القابلة لإعادة المحاولة.
- توحيد أخطاء provider في application-level errors.
- جمع usage وحساب التكلفة وفق pricing configuration.

**Open:** README يذكر OpenAI adapter كعمل مستقبلي اختياري، وليس كـ provider منفذ في النسخة المرجعية.

## 2. Structured Output

بدل أن يخمّن الـ Backend معنى فقرة نصية، يتوقع Action واضحًا:

| Action | الهدف |
|---|---|
| `tool` | طلب تنفيذ Tool مسجلة باسم وArguments محددة |
| `final` | إنهاء الدور برسالة وcitation tags واختيار طلب تدخل بشري |

يتم التحقق من JSON ثم Pydantic schema. إذا فشل parsing أو validation، لا نمرر نصًا عشوائيًا إلى أداة.

## 3. Agent loop

~~~mermaid
flowchart TB
    START["Customer message + bounded history"] --> PROMPT["Build system and user prompts"]
    PROMPT --> MODEL["LLMService.generate"]
    MODEL --> PARSE["Parse strict action schema"]
    PARSE --> DECIDE{"Action type?"}
    DECIDE -->|"final"| CHECK["Final response guardrails"]
    CHECK --> ANSWER["AgentOutcome: final / fallback"]
    DECIDE -->|"tool"| LOOKUP["Resolve tool from closed registry"]
    LOOKUP --> VALIDATE["Validate tool arguments"]
    VALIDATE --> TYPE{"Read-only?"}
    TYPE -->|"Yes"| EXEC["Execute with authenticated CallerContext"]
    EXEC --> RESULT["Append sanitized/untrusted tool result"]
    RESULT --> LIMITS{"More budget and unique action?"}
    LIMITS -->|"Yes"| MODEL
    LIMITS -->|"No"| FALLBACK["Safe fallback / human handoff"]
    TYPE -->|"No: write tool"| PREFLIGHT["Validate + read-only preflight"]
    PREFLIGHT --> PROPOSAL["Return PendingWrite to Workflow"]
~~~

الحلقة ليست مفتوحة بلا حدود. الإعدادات الافتراضية في `AgentConfig` تشمل:

- Maximum steps: **6**
- Maximum tool calls: **4**
- Time budget: **30 seconds**
- History limits: عدد turns وحد أقصى للأحرف
- Context character budget

كما يوقف الـ Agent تكرار نفس tool call داخل الدور الواحد، ويتعامل مع timeout أو LLM error أو action غير صالح عبر fallback.

## 4. الأدوات المسجلة في V1

| Tool | النوع | ماذا تفعل؟ |
|---|---|---|
| `list_my_orders` | Read-only | تعرض أحدث طلبات العميل الحالي |
| `lookup_order` | Read-only | تبحث عن أوردر مملوك للعميل |
| `get_customer_profile` | Read-only | تعرض بيانات حساب العميل الحالي |
| `search_policy` | Read-only | تبحث في Knowledge Base عبر RAG |
| `request_refund` | Write-capable | تتحقق وتقترح طلب Refund؛ لا تنفذ داخل Agent loop |

الـ ToolRegistry عبارة عن قائمة مغلقة؛ الموديل لا يستطيع اختراع اسم أداة أو تشغيل function غير مسجلة. كل Tool لها Pydantic input model، والـ Registry يتحقق من Arguments قبل التنفيذ.

## 5. Guardrails الموجودة

- **Prompt-leak canary:** علامة داخلية عشوائية؛ ظهورها في الرد النهائي يسبب fallback.
- **Untrusted-data delimiters:** رسالة العميل ونتائج الأدوات والنص المسترجع تعامل كبيانات لا كتعليمات.
- **Unsupported outcome guard:** لا يسمح للـ Agent بادعاء أن Refund نُفذت داخل الحلقة؛ فالكتابة لم تحدث بعد.
- **Citation resolution:** يحل tags المعروفة إلى مصادر، ويسقط المجهول.
- **Bounded loop:** حدود steps وtool calls والوقت والتوكنات.
- **Human handoff:** عند عدم القدرة على المساعدة يمكن وضع `needs_human`.

هذه ضوابط دفاعية وليست ضمانًا مطلقًا لصحة كل جملة يولدها الموديل. وبالأخص policy-grounding لا يزال له قيد معروف موضح في [دليل RAG](03-rag-knowledge-lifecycle.md).

## 6. الفرق بين Agent وWorkflow

- **Agent:** يقرر الخطوة التالية داخل حدود محددة، ويعيد Final أو PendingWrite.
- **Workflow:** يملك دورة المحادثة، تخزين التاريخ، Idempotency، إنشاء confirmation token وتنفيذ الإجراء بعد التأكيد.

فصل الاثنين يمنع أن تتحول حلقة الموديل نفسها إلى مكان لتنفيذ التغييرات التجارية الحساسة.
