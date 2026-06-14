import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Typography } from 'antd';

interface MarkdownContentProps {
  content: string;
  compact?: boolean;
}

export function MarkdownContent({ content, compact = false }: MarkdownContentProps) {
  return (
    <div className={compact ? 'markdown-content markdown-content-compact' : 'markdown-content'}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a({ href, children }) {
            return <Typography.Link href={href} target="_blank" rel="noreferrer">{children}</Typography.Link>;
          },
          code({ className, children, ...props }) {
            const inline = !className;
            if (inline) {
              return <code className="markdown-inline-code" {...props}>{children}</code>;
            }
            return <code className={className} {...props}>{children}</code>;
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
