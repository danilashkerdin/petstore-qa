/** Normalised HTTP response used by the oracle, the client and the mutation proxy. */
export interface HttpResponse {
  status: number;
  headers: Headers;
  body: string;
}

/** MIME type without parameters, lower-case: ``application/json; charset=utf-8`` → ``application/json``. */
export function mediaType(contentType: string | null | undefined): string {
  return (contentType ?? '').split(';')[0]?.trim().toLowerCase() ?? '';
}

export const JSON_TYPE = 'application/json';
export const XML_TYPE = 'application/xml';
export const FORM_TYPE = 'application/x-www-form-urlencoded';
export const OCTET_TYPE = 'application/octet-stream';
