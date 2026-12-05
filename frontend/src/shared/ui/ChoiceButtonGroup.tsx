import './ui.css';

export type Choice<T extends string> = {value: T; label: string};

export type ChoiceButtonGroupProps<T extends string> = {
  /** 그룹 설명. 화면에 보이는 텍스트로 렌더링된다. */
  legend: string;
  options: Choice<T>[];
  value: T | null;
  onChange: (value: T) => void;
  disabled?: boolean;
  direction?: 'horizontal' | 'vertical';
};

/** <select>와 드롭다운 대신 쓰는 버튼 그룹. 각 선택지는 실제 <button>이다. */
export function ChoiceButtonGroup<T extends string>({legend, options, value, onChange, disabled = false, direction = 'horizontal'}: ChoiceButtonGroupProps<T>) {
  return (
    <fieldset className={`kg-choices${direction === 'vertical' ? ' kg-choices--vertical' : ''}`} disabled={disabled}>
      <legend className="kg-choices__legend">{legend}</legend>
      <div className="kg-choices__list">
        {options.map(option => (
          <button
            key={option.value}
            type="button"
            className="kg-choice"
            aria-pressed={option.value === value}
            onClick={() => onChange(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
