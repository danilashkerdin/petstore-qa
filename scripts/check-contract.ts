/**
 * The frozen contract must be a valid OpenAPI 3.0 document and its sha256 must equal the pin (ADR-001).
 * Runs in the `static` CI job before any container is up; TC-CON-001/002 check the same properties
 * as part of the suite. Exit 1 on the first violated property.
 */
import { EXPECTED_SHA256, sha256Hex, spec, specBytes, validateSpec } from '../src/qa/contract/spec.js';

const actual = sha256Hex(specBytes());
if (actual !== EXPECTED_SHA256) {
  console.error(`contract sha256 ${actual} != pinned ${EXPECTED_SHA256}`);
  process.exit(1);
}
const problems = validateSpec(spec());
if (problems.length > 0) {
  console.error(`frozen contract is not a valid OpenAPI 3.0 document:\n  ${problems.join('\n  ')}`);
  process.exit(1);
}
console.log(`contract sha256 ${actual} (pin ok) · valid OpenAPI 3.0 document`);
