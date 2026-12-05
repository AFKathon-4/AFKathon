import {toErrorMessage} from './status';
import './ui.css';

export type ErrorMessageProps = {
  /** 예외 객체 또는 문장. 예외는 사람이 읽을 수 있는 문장으로 바뀐다. */
  error: unknown;
  title?: string;
};

export function ErrorMessage({error, title = '문제가 생겼습니다'}: ErrorMessageProps) {
  if (error === null || error === undefined || error === '') return null;
  const message = typeof error === 'string' ? error : toErrorMessage(error);
  return (
    <div className="kg-error" role="alert">
      <strong>{title}</strong>
      {message}
    </div>
  );
}
