import type {HTMLAttributes, ReactNode} from 'react';
import './ui.css';

export type CardProps = Omit<HTMLAttributes<HTMLElement>, 'title'> & {
  title?: ReactNode;
  /** 제목 태그 수준. 기본 h2. */
  titleAs?: 'h2' | 'h3' | 'h4';
  tone?: 'default' | 'muted' | 'highlight';
  children?: ReactNode;
};

export function Card({title, titleAs: Title = 'h2', tone = 'default', className, children, ...rest}: CardProps) {
  const classes = ['kg-card', tone !== 'default' && `kg-card--${tone}`, className].filter(Boolean).join(' ');
  return (
    <section {...rest} className={classes}>
      {title && <Title className="kg-card__title">{title}</Title>}
      {children}
    </section>
  );
}
