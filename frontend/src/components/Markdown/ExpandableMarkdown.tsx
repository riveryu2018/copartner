import { useMemo, useState } from 'react';
import { Button, Modal } from 'antd';
import { MarkdownContent } from './MarkdownContent';

interface ExpandableMarkdownProps {
  content: string;
  previewLines?: number;
}

export function ExpandableMarkdown({ content, previewLines = 8 }: ExpandableMarkdownProps) {
  const [open, setOpen] = useState(false);
  const lines = useMemo(() => content.split(/\r?\n/), [content]);
  const shouldCollapse = lines.length > previewLines;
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
        title="完整回复"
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
