import { Editor } from '@monaco-editor/react';

// A Python editor. `readOnly` is for display; otherwise typing calls onChange(text).
export default function CodeEditor({ value, onChange, readOnly = false, height = 260 }) {
  return (
    <div className="editor-box">
      <Editor
        height={height}
        language="python"
        theme="vs-dark"
        value={value}
        onChange={(text) => onChange?.(text ?? '')}
        loading={<p className="state">Loading editor...</p>}
        options={{ readOnly, minimap: { enabled: false }, fontSize: 13, scrollBeyondLastLine: false }}
      />
    </div>
  );
}
