import {draft, conforms, text, requireValue} from './activity.mjs';

export function contractFields(spec) {
  draft(spec);
  requireValue(text(spec.retry_if), '缺重试条件');
  requireValue(spec.side_effects !== 'none' || !spec.semantic, '语义验收须另交独立判断，转旧版复核');
  return (side,value) => conforms(value,spec[side]) && Object.values(value).every(finite);
}

function finite(value) {
  return Array.isArray(value) ? value.every(finite) : typeof value !== 'number' || Number.isFinite(value);
}
