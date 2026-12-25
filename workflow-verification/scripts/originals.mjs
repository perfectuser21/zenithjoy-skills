import {isDeepStrictEqual as equal} from 'node:util';

export function validOriginal(record, ref) {
  return typeof ref === 'string' && ref.length > 0 && ref === ref.trim()
    && record?.ref === ref && equal(record, JSON.parse(JSON.stringify(record)));
}

export function originalsMatch(originals, claims) {
  if (!originals || typeof originals !== 'object' || Array.isArray(originals)) return false;
  const index = new Map();
  for (const [role, records] of Object.entries(originals)) {
    if (!Object.hasOwn(claims, role) || !Array.isArray(records)) return false;
    for (const record of records) {
      if (!validOriginal(record, record?.ref) || index.has(record.ref)) return false;
      index.set(record.ref, {role, record});
    }
  }

  function fetchOriginal(role, ref) {
    const entry = index.get(ref);
    return entry?.role === role ? entry.record : undefined;
  }

  for (const [role, records] of Object.entries(claims)) {
    for (const claim of records) {
      if (!claim || !equal(fetchOriginal(role, claim.ref), claim)) return false;
      index.delete(claim.ref);
    }
  }
  return true;
}
