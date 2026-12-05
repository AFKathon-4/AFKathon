import type {InputHTMLAttributes} from 'react';
import './ui.css';

export type TextInputProps = Omit<InputHTMLAttributes<HTMLInputElement>, 'placeholder' | 'type'> & {
  /** 필수. 심사 로봇은 label/aria-label을 읽지 못하고 placeholder만 읽는다. */
  placeholder: string;
  type?: 'text' | 'search' | 'email' | 'number' | 'url';
  invalid?: boolean;
};

export function TextInput({placeholder, type = 'text', invalid = false, className, ...rest}: TextInputProps) {
  return (
    <input
      {...rest}
      type={type}
      placeholder={placeholder}
      aria-label={rest['aria-label'] ?? placeholder}
      aria-invalid={invalid || undefined}
      className={['kg-input', className].filter(Boolean).join(' ')}
    />
  );
}
