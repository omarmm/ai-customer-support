# 02 — رحلة طلب العميل من البداية للنهاية

هذا هو أهم مسار لفهم النظام عمليًا. المثال: عميل مسجل الدخول يكتب «عايز أسترد فلوس آخر أوردر».

## 1. الرسالة الأولى

~~~mermaid
sequenceDiagram
    actor Customer
    participant API as FastAPI
    participant Auth as Bearer auth
    participant WF as SupportWorkflow
    participant DB as PostgreSQL
    participant Agent as SupportAgent
    participant LLM as LLMService
    participant Tools as ToolRegistry

    Customer->>API: POST /v1/support/messages
    API->>Auth: Verify signed token
    Auth-->>API: CallerContext(customer_id, correlation_id)
    API->>WF: InboundMessage
    WF->>DB: Find stored reply by customer/conversation/message ID
    alt Message already handled
      DB-->>WF: Stored reply
      WF-->>API: Same reply (no re-execution)
    else New message
      WF->>DB: Load conversation history
      WF->>Agent: run(caller, history, text)
      loop Bounded model/tool steps
        Agent->>LLM: JSON action request
        LLM-->>Agent: tool action or final action
        opt Read-only tool action
          Agent->>Tools: Validate and execute with caller identity
          Tools-->>Agent: ToolResult
        end
      end
      Agent-->>WF: Final answer or pending write
      WF->>DB: Store reply / pending action
      WF-->>API: SupportReply
    end
    API-->>Customer: JSON response
~~~

الـ API contract الأساسي:

- Endpoint: `POST /v1/support/messages`
- Bearer token يحدد هوية العميل.
- Body يحتوي `conversation_id` و`message_id` و`text`، ويمكن أن يحتوي `confirmation_token` عند التأكيد.
- `correlation_id` يستخدم لربط أحداث الطلب في السجلات.

## 2. كيف يختار الـ Agent الخطوة؟

الموديل لا يرجع نصًا حرًا فقط؛ بل يرجع واحدًا من شكلين أساسيين:

~~~json
{
  "action": "tool",
  "tool": "list_my_orders",
  "args": {}
}
~~~

أو:

~~~json
{
  "action": "final",
  "message": "Your order is ...",
  "citations": [],
  "needs_human": false
}
~~~

يتم تحليل القرار باستخدام Pydantic discriminated union. إذا كان JSON غير صالح أو الـ action غير مطابق، فالنتيجة Fallback بدل تنفيذ قرار غير مفهوم.

## 3. حالة القراءة: السؤال عن أوردر

1. الـ Agent يطلب أداة مثل `list_my_orders` أو `lookup_order`.
2. الـ ToolRegistry يتحقق من اسم الأداة ومن شكل Arguments.
3. الأداة تستخدم `CallerContext.customer_id` القادم من المصادقة.
4. الاستعلام يقيّد الأوردر بمالك الحساب.
5. لو الأوردر لا يخص العميل، تكون النتيجة مثل الأوردر غير الموجود؛ لا نكشف وجوده.

## 4. حالة الكتابة: طلب Refund

~~~mermaid
sequenceDiagram
    actor C as Customer
    participant API as FastAPI
    participant WF as SupportWorkflow
    participant A as Agent
    participant T as RequestRefundTool
    participant DB as PostgreSQL
    participant D as RefundService

    C->>API: "I want a refund"
    API->>WF: Authenticated message
    WF->>A: Run agent
    A->>T: Propose request_refund
    Note over A,T: Tool is read_only=false
    A->>T: Validate arguments + preflight only
    T->>DB: Check ownership, remaining amount, refund window
    DB-->>T: Preflight result
    T-->>A: Eligible proposal inputs
    A-->>WF: PendingWrite (no write executed)
    WF->>DB: Store token hash + exact action arguments + expiry
    WF-->>C: Amount/order + confirmation token

    C->>API: Send confirmation token
    API->>WF: Confirmation request
    WF->>DB: Validate caller, conversation, expiry, hash
    WF->>DB: Atomically claim unused token
    WF->>T: Execute with allow_write=true
    T->>DB: Verify ownership
    T->>D: request_refund(order_id, amount)
    D->>DB: SELECT order FOR UPDATE
    D->>D: Validate amount, window and cumulative limit
    D->>DB: Insert refund(status=requested)
    DB-->>D: New refund record
    D-->>T: Result
    T-->>WF: ToolResult
    WF-->>C: Refund request submitted
~~~

### ما الذي يحمي عملية التأكيد؟

- الـ Token الأصلي لا يخزن كنص صريح؛ المخزن هو SHA-256 hash.
- الرمز مرتبط بالعميل والمحادثة والأداة والـ arguments.
- الرمز له expiry ويُستخدم مرة واحدة.
- يتم claim ذريًّا بشرط أن `used_at IS NULL`.
- الـ RefundService يستخدم transaction و`SELECT ... FOR UPDATE` على الأوردر.
- حتى بعد إنشاء السجل، حالته الأولية `requested`؛ هذا لا يعني أن الأموال تم تحويلها أو أن Refund أصبحت `processed`.

## 5. Idempotency والتعامل مع إعادة الإرسال

الـ UniqueConstraint على `customer_id + conversation_id + message_id` يجعل إعادة نفس الرسالة ترجع الرد المخزن بدل تكرار تنفيذها. هذه حماية على مستوى الرسالة. أما confirmation token فيحمي تنفيذ الإجراء الحساس نفسه من إعادة الاستخدام.

## 6. الحالات النهائية المحتملة

| النتيجة | المعنى |
|---|---|
| Final reply | إجابة أو معلومة للعميل |
| Pending confirmation | إجراء مقترح ينتظر موافقة العميل |
| Fallback / needs human | توقف آمن بسبب خطأ أو حد تشغيل أو عدم القدرة على الإكمال |
| Tool error | الأداة رفضت الطلب أو فشلت، ولم يثبت نجاح الإجراء |

المصادر:

- `src/app/api/support.py`
- `src/app/workflow/support.py`
- `src/app/agent/agent.py`
- `src/app/tools/base.py`
- `src/app/tools/builtin.py`
- `src/app/domain/services/refund_service.py`
- `src/app/domain/models/support.py`
