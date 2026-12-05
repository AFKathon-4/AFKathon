import type {ButtonHTMLAttributes, ReactNode} from 'react';
import './ui.css';

export type ButtonVariant = 'primary' | 'secondary' | 'danger';

export type ButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children'> & {
  variant?: ButtonVariant;
  /** true면 비활성화하고 loadingText를 보여준다. */
  loading?: boolean;
  loadingText?: string;
  block?: boolean;
  children: ReactNode;
};

/** 클릭 가능한 모든 동작은 이 컴포넌트(실제 <button>)로 만든다. */
export function Button({variant = 'primary', loading = false, loadingText = '처리 중…', block = false, disabled, type = 'button', className, children, ...rest}: ButtonProps) {
  const classes = ['kg-button', `kg-button--${variant}`, block && 'kg-button--block', className].filter(Boolean).join(' ');
  return (
    <button {...rest} type={type} className={classes} disabled={disabled || loading} aria-busy={loading || undefined}>
      {loading ? loadingText : children}
    </button>
  );
}
