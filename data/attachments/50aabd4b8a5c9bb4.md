# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: l1_contract/response-conformance.spec.ts >> TC-CON-010 [createUsersWithListInput:xml] >> Happy-path response conforms for every operation × media type
- Location: src/qa/test.ts:157:7

# Error details

```
Error: POST /user/createWithList returned 200 which does not conform to the contract:
  - POST /user/createWithList → 200: XML root element is <users>, contract declares <user>

Response body: <?xml version="1.0" encoding="UTF-8" standalone="yes"?><users><User><email>qa_u_93692177_420@example.com</email><firstName>QA</firstName><id>0</id><lastName>User</lastName><password>correct-horse-battery-staple</password><phone>+1-555-0100</phone><userStatus>1</userStatus><username>qa_u_93692177_420</username></User></users>
```

# Test source

```ts
  3   | import { Schemas, responseSchemaPointer } from './schemas.js';
  4   | import { operation, type JsonSchema } from './spec.js';
  5   | 
  6   | export const schemas = new Schemas();
  7   | 
  8   | const RFC3339 = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$/;
  9   | export const isRfc3339 = (v: string): boolean => RFC3339.test(v);
  10  | 
  11  | /** Declared response headers must be present and match their schema. */
  12  | export function headerViolations(
  13  |   headers: Headers,
  14  |   declared: Record<string, { schema?: JsonSchema }>,
  15  | ): string[] {
  16  |   const out: string[] = [];
  17  |   for (const [name, spec] of Object.entries(declared)) {
  18  |     const value = headers.get(name);
  19  |     if (value === null) {
  20  |       out.push(`declared header '${name}' is missing`);
  21  |       continue;
  22  |     }
  23  |     const schema = spec.schema ?? {};
  24  |     if (schema.type === 'integer' && !/^-?\d+$/.test(value))
  25  |       out.push(`header '${name}'=${JSON.stringify(value)} is not an integer`);
  26  |     if (schema.format === 'date-time' && !isRfc3339(value))
  27  |       out.push(`header '${name}'=${JSON.stringify(value)} is not an RFC 3339 date-time`);
  28  |   }
  29  |   return out;
  30  | }
  31  | 
  32  | /** Well-formed XML + root element as declared by ``xml.name`` (arrays are not name-checked). */
  33  | export function xmlViolations(body: string, schema: JsonSchema | undefined): string[] {
  34  |   const wellFormed = XMLValidator.validate(body);
  35  |   if (wellFormed !== true) {
  36  |     return [`XML body is not well-formed: ${wellFormed.err.msg} (line ${wellFormed.err.line})`];
  37  |   }
  38  |   const resolved = resolveRef(schema);
  39  |   if (!resolved) return [];
  40  |   const name = (resolved.xml as { name?: string } | undefined)?.name;
  41  |   if (resolved.type === 'array' || !name || name.startsWith('#')) return [];
  42  |   const root = body.match(/<\s*([A-Za-z_][\w.-]*)/)?.[1];
  43  |   return root?.toLowerCase() === name.toLowerCase()
  44  |     ? []
  45  |     : [`XML root element is <${root}>, contract declares <${name}>`];
  46  | }
  47  | 
  48  | function resolveRef(schema: JsonSchema | undefined): JsonSchema | undefined {
  49  |   let s = schema;
  50  |   for (let i = 0; s?.$ref && i < 16; i++) {
  51  |     const ref = s.$ref as string;
  52  |     s = ref.startsWith('#/components/schemas/')
  53  |       ? schemas.ref(ref.slice('#/components/schemas/'.length))
  54  |       : undefined;
  55  |   }
  56  |   return s;
  57  | }
  58  | 
  59  | /** Everything in ``response`` that does not conform to the contract for ``method path`` (ADR-001). */
  60  | export function violations(response: HttpResponse, method: string, path: string): string[] {
  61  |   const op = operation(method, path);
  62  |   const label = `${op.key} → ${response.status}`;
  63  |   const numeric = op.declaredStatuses.filter((s) => /^\d+$/.test(s)).map(Number);
  64  |   if (!numeric.includes(response.status) && !op.declaredStatuses.includes('default')) {
  65  |     return [
  66  |       `${label}: status ${response.status} is not declared (declared: ${op.declaredStatuses.join(', ')})`,
  67  |     ];
  68  |   }
  69  |   const out: string[] = [];
  70  |   const content = op.response(response.status)?.content ?? {};
  71  |   const media = mediaType(response.headers.get('content-type'));
  72  |   if (Object.keys(content).length > 0) {
  73  |     if (!(media in content)) {
  74  |       out.push(
  75  |         `${label}: Content-Type '${media}' is not declared (declared for ${response.status}: ${Object.keys(content).join(', ')})`,
  76  |       );
  77  |     } else {
  78  |       const schema = op.responseSchema(response.status, media);
  79  |       if (media === JSON_TYPE && schema) {
  80  |         try {
  81  |           out.push(
  82  |             ...schemas
  83  |               .errors(JSON.parse(response.body), responseSchemaPointer(op, response.status, media))
  84  |               .map((e) => `${label}: ${e}`),
  85  |           );
  86  |         } catch {
  87  |           out.push(`${label}: body is not valid JSON_TYPE: ${response.body.slice(0, 200)}`);
  88  |         }
  89  |       } else if (media === XML_TYPE && schema) {
  90  |         out.push(...xmlViolations(response.body, schema).map((e) => `${label}: ${e}`));
  91  |       }
  92  |     }
  93  |   }
  94  |   out.push(
  95  |     ...headerViolations(response.headers, op.responseHeaders(response.status)).map((e) => `${label}: ${e}`),
  96  |   );
  97  |   return out;
  98  | }
  99  | 
  100 | export function assertConforms(response: HttpResponse, method: string, path: string): void {
  101 |   const found = violations(response, method, path);
  102 |   if (found.length > 0) {
> 103 |     throw new Error(
      |           ^ Error: POST /user/createWithList returned 200 which does not conform to the contract:
  104 |       `${method.toUpperCase()} ${path} returned ${response.status} which does not conform to the contract:\n` +
  105 |         found.map((p) => `  - ${p}`).join('\n') +
  106 |         `\n\nResponse body: ${response.body.slice(0, 500)}`,
  107 |     );
  108 |   }
  109 | }
  110 | 
```