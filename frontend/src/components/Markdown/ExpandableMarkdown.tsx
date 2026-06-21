import { useMemo, useState } from 'react';
import { Button, Modal } from 'antd';
import { MarkdownContent } from './MarkdownContent';

interface ExpandableMarkdownProps {
  content: string;
  previewLines?: number;
  forceExpandable?: boolean;
  isStreaming?: boolean;
}

export function ExpandableMarkdown({ content, previewLines = 8, forceExpandable = false, isStreaming = false }: ExpandableMarkdownProps) {
  const [open, setOpen] = useState(false);
  const lines = useMemo(() => content.split(/\r?\n/), [content]);
  const shouldCollapse = forceExpandable || lines.length > previewLines;
  const preview = shouldCollapse ? lines.slice(0, previewLines).join('\n') : content;

  if (!shouldCollapse) {
    return <MarkdownContent content={content} />;
  }

  return (
    <>
      <div className="expandable-markdown-preview">
        <MarkdownContent content={preview} />
        <div className="expandable-markdown-fade" />
      </div>
      <Button type="link" size="small" className="expandable-markdown-open" onClick={() => setOpen(true)}>
        展开完整内容
      </Button>
      <Modal
        title={isStreaming ? '完整回复（生成中）' : '完整回复'}
        open={open}
        footer={null}
        width={820}
        onCancel={() => setOpen(false)}
      >
        <div className="expandable-markdown-modal">
          <MarkdownContent content={content} />
        </div>
      </Modal>
    </>
  );
}
