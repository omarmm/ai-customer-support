# 05 — البيانات وحدود الثقة والأمان

## 1. نوعان مختلفان من التخزين

| PostgreSQL | Qdrant |
|---|---|
| Customers | Document chunks |
| Orders | Embedding vectors |
| Refunds | Vector payload metadata |
| Support messages | Immutable index generations |
| Pending confirmation actions | Active generation alias |

PostgreSQL هو مصدر الحقيقة للبيانات المالية والتجارية. Qdrant محرك بحث دلالي للمعرفة. لا نستخدم نتيجة Vector Search لإثبات ملكية Order أو السماح بعملية Refund.

## 2. نموذج البيانات الأساسي

~~~mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : owns
    ORDER ||--o{ REFUND : has
    CUSTOMER ||--o{ SUPPORT_MESSAGE : sends
    CUSTOMER ||--o{ PENDING_ACTION : confirms

    CUSTOMER {
      int id PK
      string name
      string email UK
      datetime created_at
    }
    ORDER {
      int id PK
      int customer_id FK
      decimal amount
      enum status
      datetime created_at
    }
    REFUND {
      int id PK
      int order_id FK
      decimal amount
      enum status
      datetime created_at
    }
    SUPPORT_MESSAGE {
      int id PK
      int customer_id FK
      string conversation_id
      string message_id
      text user_text
      text reply_json
    }
    PENDING_ACTION {
      int id PK
      int customer_id FK
      string conversation_id
      string token_hash UK
      string tool_name
      text args_json
      string args_hash
      datetime expires_at
      datetime used_at
    }
~~~

هذا مخطط للعلاقات الأساسية الموجودة في SQLAlchemy models. لا يمثل كل index أو كل عمود في قاعدة البيانات.

## 3. من أين تأتي هوية العميل؟

~~~mermaid
flowchart LR
    TOKEN["Bearer token"] --> VERIFY["Verify signature + expiry"]
    VERIFY --> CALLER["CallerContext"]
    CALLER --> TOOL["Tool receives caller"]
    TOOL --> QUERY["Database query constrained by customer_id"]
    QUERY --> DATA["Only caller-owned data"]
~~~

الـ Agent لا يرسل customer_id ليختار الحساب الذي يعمل نيابة عنه. الـ API يستخرج الهوية من الـ Bearer token ثم يمرر `CallerContext` للأدوات. لذلك لا يجب الوثوق بمعرّف عميل يأتي من prompt أو tool arguments.

## 4. حد الكتابة الحساسة

~~~mermaid
flowchart TB
    MODEL["LLM proposes request_refund"] --> VALIDATE["Validate schema"]
    VALIDATE --> PREFLIGHT["Read-only ownership and eligibility check"]
    PREFLIGHT --> USER["Ask customer to confirm"]
    USER --> TOKEN["Hash-only, expiring, caller-bound token"]
    TOKEN --> CLAIM["Atomic single-use claim"]
    CLAIM --> SERVICE["RefundService"]
    SERVICE --> LOCK["Lock order row"]
    LOCK --> RULES["Amount + window + cumulative rules"]
    RULES --> TX["Insert REQUESTED refund inside transaction"]
~~~

### قواعد Refund التي يطبقها Domain Service

1. المبلغ أكبر من صفر.
2. الأوردر موجود.
3. الطلب داخل نافذة الاسترداد (30 يومًا افتراضيًا).
4. المبلغ لا يتجاوز قيمة الأوردر.
5. إجمالي المبالغ المستردة غير المرفوضة + الطلب الجديد لا يتجاوز قيمة الأوردر.
6. قفل صف الأوردر يقلل خطر تجاوز الحد عند وجود طلبات متزامنة.

حالات Refund في الـ model: `requested`, `approved`, `processed`, `rejected`. إنشاء سجل `requested` لا يعني أن نظام دفع خارجي نفذ التحويل.

## 5. ضوابط وحدود يجب عدم المبالغة في وصفها

| المجال | ما هو موجود | ما لا ينبغي ادعاؤه |
|---|---|---|
| Auth | HMAC bearer token محلي/تطويري | ليس OAuth/OIDC أو Identity Provider إنتاجيًا |
| Ownership | استعلامات Order مقيّدة بالعميل | لا يعني أن كل أنواع الوصول المستقبلية مغطاة تلقائيًا |
| Confirmation | Hash + expiry + caller binding + atomic claim | ليس نظام موافقات عام لكل إجراءات الشركة |
| Refund rules | Domain service + transaction + row lock | لا يوجد تكامل دفع يثبت تحويل المال في هذا التدفق |
| Prompt injection | delimiters وتعليمات وحدود تنفيذ | ليست حماية مطلقة من كل هجوم Prompt Injection |
| Citations | ربط tag بمصدر مسترجع | لا يثبت وحده أن المصدر يستلزم الادعاء |

## 6. الواجهات المحلية

بحسب `main.py`، يتم تضمين `dev_router` فقط عندما تكون `APP_ENV=local`. ويشمل ذلك مسارات مثل:

- `/demo`
- `/knowledge`
- `/v1/dev/token`
- `/v1/dev/model`
- `/v1/dev/knowledge` وما يتصل بها

هذه مفيدة للتجربة وإدارة بيانات العرض، لكنها ليست واجهة إدارة إنتاجية مصادقًا عليها بصلاحيات Admin متعددة الأدوار.

مصادر الكود:

- `src/app/api/auth.py`
- `src/app/api/support.py`
- `src/app/tools/base.py`
- `src/app/tools/builtin.py`
- `src/app/domain/services/refund_service.py`
- `src/app/domain/models/`
