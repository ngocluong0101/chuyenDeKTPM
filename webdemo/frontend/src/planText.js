export const srcText = (v) => {
  if (!v) return '?';
  if (v.from === 'const') return JSON.stringify(v.value);
  if (v.from === 'incident') return `sự_cố.${v.key}`;
  return `${v.step}.${v.output}`;
};

export function describeStep(s, tools) {
  if (s.type === 'action') {
    const risk = s.tool === 'NONE' ? 'missing' : (tools && tools[s.tool] && tools[s.tool].risk) || '?';
    const binds = Object.entries(s.inputs || {})
      .map(([p, v]) => `${p}=${srcText(v)}`)
      .join(', ');
    return { id: s.id, kind: 'Hành động', title: s.description, detail: `${s.tool}(${binds}) → ${s.next || 'KẾT THÚC'}`, risk };
  }
  if (s.type === 'condition') {
    return {
      id: s.id, kind: 'Điều kiện', title: s.description,
      detail: `${srcText(s.left)} ${s.op} ${srcText(s.right)} ? đúng → ${s.on_true}, sai → ${s.on_false}`,
    };
  }
  return { id: s.id, kind: 'Sự kiện', title: s.description, detail: `chờ ${s.seconds} giây → ${s.next}` };
}
