import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Shell } from '../components/Shell';
import { api } from '../api';
import { loadMe } from '../access';
import { takeMemoIntent } from '../intent';
import type { MemoIntent } from '../intent';
import type { EmployeeItem, Memo, MemoStatus, MemoType } from '../types';
import { formatDate } from '../format';

/** Кто вправе оформить записку за другого: руководитель и кадровая служба. */
const CREATE_FOR_OTHERS = ['ADMIN', 'HR', 'PM'];

const STATUS_BADGE: Record<MemoStatus, string> = {
  DRAFT: 'badge-neutral',
  PENDING_PM: 'badge-warn',
  PENDING_HR: 'badge-info',
  APPROVED: 'badge-ok',
  REJECTED: 'badge-danger',
  CANCELLED: 'badge-neutral'
};

const TYPE_TITLE: Record<MemoType, string> = {
  VACATION: 'Отпуск',
  SICK_LEAVE: 'Больничный',
  OTHER: 'Прочее'
};

const ACTION_TITLE: Record<string, string> = {
  'approve-pm': 'Виза руководителя',
  'approve-hr': 'Утвердить',
  cancel: 'Отозвать',
  reject: 'Отклонить'
};

/**
 * Служебные записки: список, создание, согласование.
 *
 * Кнопки действий берутся из allowedActions — маршрут согласования
 * (BR-003, BR-029) живёт на сервере, клиент его не повторяет.
 */
export function MemosPage() {
  const [memos, setMemos] = useState<Memo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [onlyPending, setOnlyPending] = useState(false);
  const [role, setRole] = useState<string | null>(null);
  const [roleReady, setRoleReady] = useState(false);
  const [employees, setEmployees] = useState<EmployeeItem[]>([]);
  const [employeesLoading, setEmployeesLoading] = useState(false);
  /** Намерение с другого экрана: «открой форму записки на этого человека». */
  const [intent] = useState<MemoIntent | null>(() => takeMemoIntent());
  const intentHandled = useRef(false);

  const canChooseEmployee = role !== null && CREATE_FOR_OTHERS.includes(role);

  useEffect(() => {
    let alive = true;
    loadMe()
      .then((me) => { if (alive) setRole(me.role); })
      .catch(() => { if (alive) setRole(null); })
      .finally(() => { if (alive) setRoleReady(true); });
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    if (!canChooseEmployee) {
      return;
    }
    let alive = true;
    setEmployeesLoading(true);
    // Список тот же, что у каталога сотрудников: руководителю сервер отдаёт
    // только его команду, кадровой службе и администратору — всех.
    api.employees({ page: 0, size: 200, search: '', department: '' })
      .then((page) => { if (alive) setEmployees(page.content.filter((employee) => employee.active)); })
      .catch(() => { if (alive) setEmployees([]); })
      .finally(() => { if (alive) setEmployeesLoading(false); });
    return () => { alive = false; };
  }, [canChooseEmployee]);

  useEffect(() => {
    // Намерение пришло, а оформить запись за другого роль не вправе: честно
    // объясняем это, а не создаём молча записку на самого пользователя.
    if (!roleReady || !intent || canChooseEmployee || intentHandled.current) {
      return;
    }
    intentHandled.current = true;
    setNotice('Записку за сотрудника оформляет его руководитель или кадровая служба. '
      + 'Здесь можно оформить записку на себя.');
  }, [roleReady, intent, canChooseEmployee]);

  const load = () => {
    setLoading(true);
    setError(null);
    (onlyPending ? api.pendingMemos() : api.memos())
      .then(setMemos)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, [onlyPending]);

  const act = (memo: Memo, action: string, reason?: string) => {
    setError(null);
    setNotice(null);
    api.memoAction(memo.id, action as 'approve-pm' | 'approve-hr' | 'cancel' | 'reject', reason)
      // Сообщение строится по ответу сервера: показывать прежний статус было бы враньём.
      .then((updated) => { setNotice('Готово: ' + updated.employeeName + ' — ' + updated.statusTitle); load(); })
      .catch((e: Error) => setError(e.message));
  };

  return (
    <Shell
      active="memos"
      crumbs={['Люди', 'Записки']}
      actions={
        <>
          <button className="btn btn-sm btn-outline" type="button" onClick={load}>Обновить</button>
          <MemosForm
            intent={intent}
            canChooseEmployee={canChooseEmployee}
            employees={employees}
            employeesLoading={employeesLoading}
            onCreated={load}
            onError={setError}
            onNotice={setNotice}
          />
        </>
      }
    >
      <div className="row" style={{ alignItems: 'flex-start', marginBottom: 20 }}>
        <div>
          <div className="micro mb-8">Люди · служебные записки</div>
          <h1 className="t-hero">Записки</h1>
          <div className="t-sm muted mt-8">
            Маршрут: виза руководителя → утверждение HR. Отклонение возможно на любом шаге.
          </div>
        </div>
      </div>

      <div className="card card-flush">
        <div className="table-toolbar">
          <div className="seg">
            <button type="button" className={!onlyPending ? 'active' : ''} onClick={() => setOnlyPending(false)}>
              Все
            </button>
            <button type="button" className={onlyPending ? 'active' : ''} onClick={() => setOnlyPending(true)}>
              Ждут моего решения
            </button>
          </div>
          <div className="spacer" />
          <span className="badge badge-neutral">{memos.length}</span>
        </div>

        <div className="table-wrap">
          <table className="table table-wide">
            <thead>
              <tr>
                <th>Сотрудник</th>
                <th>Тип</th>
                <th>Период</th>
                <th>Дней</th>
                <th>Статус</th>
                <th>Решение</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {error && <tr><td colSpan={7} className="muted" style={{ padding: 24, color: 'var(--danger)' }}>{error}</td></tr>}
              {!error && loading && <tr><td colSpan={7} className="muted" style={{ padding: 24 }}>Загрузка…</td></tr>}
              {!error && !loading && memos.length === 0 && (
                <tr><td colSpan={7} className="muted" style={{ padding: 24 }}>Записок нет</td></tr>
              )}
              {memos.map((memo) => (
                <MemoRow key={memo.id} memo={memo} onAction={act} />
              ))}
            </tbody>
          </table>
        </div>

        <div className="table-foot">
          <span className="muted t-xs">
            {notice ?? 'Всего записей: ' + memos.length}
          </span>
        </div>
      </div>
    </Shell>
  );
}

function MemoRow(props: { memo: Memo; onAction: (memo: Memo, action: string, reason?: string) => void }) {
  const { memo, onAction } = props;
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState('');

  const canReject = memo.allowedActions.includes('reject');

  return (
    <tr>
      <td>
        <div className="t-main">{memo.employeeName}</div>
        <div className="sub">{memo.department ?? '—'}</div>
      </td>
      <td>{memo.typeTitle}</td>
      <td className="muted t-xs">
        {formatDate(memo.startDate)} — {formatDate(memo.endDate)}
      </td>
      <td className="num">{memo.days}</td>
      <td>
        <span className={'badge ' + (STATUS_BADGE[memo.status] ?? 'badge-neutral')}>
          {memo.statusTitle}
        </span>
        {memo.rejectionReason && (
          <div className="t-xs muted mt-4">Причина: {memo.rejectionReason}</div>
        )}
      </td>
      <td className="muted t-xs">
        {memo.pmDecisionBy && <div>PM: {memo.pmDecisionBy}</div>}
        {memo.hrDecisionBy && <div>HR: {memo.hrDecisionBy}</div>}
        {!memo.pmDecisionBy && !memo.hrDecisionBy && '—'}
      </td>
      <td className="t-actions">
        <div className="row" style={{ gap: 6, flexWrap: 'wrap' }}>
          {memo.allowedActions
            .filter((action) => action !== 'edit' && action !== 'reject')
            .map((action) => (
              <button
                key={action}
                className="btn btn-sm btn-outline"
                type="button"
                onClick={() => onAction(memo, action)}
              >
                {ACTION_TITLE[action] ?? action}
              </button>
            ))}
          {canReject && !rejecting && (
            <button className="btn btn-sm btn-ghost" type="button" onClick={() => setRejecting(true)}>
              Отклонить
            </button>
          )}
        </div>

        {rejecting && (
          <div style={{ marginTop: 6 }}>
            <input
              className="input input-sm"
              placeholder="Причина отклонения"
              value={reason}
              onChange={(event) => setReason(event.target.value)}
            />
            <div className="row mt-4" style={{ gap: 6 }}>
              <button
                className="btn btn-sm btn-danger"
                type="button"
                disabled={!reason.trim()}
                onClick={() => { onAction(memo, 'reject', reason.trim()); setRejecting(false); setReason(''); }}
              >
                Отклонить
              </button>
              <button className="btn btn-sm btn-ghost" type="button" onClick={() => setRejecting(false)}>
                Отмена
              </button>
            </div>
          </div>
        )}
      </td>
    </tr>
  );
}

/** Форма создания записки: на кого, тип, период, причина. */
function MemosForm(props: {
  intent: MemoIntent | null;
  canChooseEmployee: boolean;
  employees: EmployeeItem[];
  employeesLoading: boolean;
  onCreated: () => void;
  onError: (message: string) => void;
  onNotice: (message: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [type, setType] = useState<MemoType>('VACATION');
  const [employeeId, setEmployeeId] = useState('');
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const cardRef = useRef<HTMLDivElement>(null);
  const intentApplied = useRef(false);

  /**
   * Намерение с карточки риска: открыть форму сразу и подставить сотрудника.
   *
   * <p>Роль приходит запросом, поэтому применяем намерение тогда, когда права
   * уже известны: иначе форма открылась бы без поля «сотрудник» и записка
   * ушла бы на автора вместо выбранного человека.
   */
  useEffect(() => {
    if (!props.intent || !props.canChooseEmployee || intentApplied.current) {
      return;
    }
    intentApplied.current = true;
    setEmployeeId(String(props.intent.employeeId));
    if (props.intent.type) {
      setType(props.intent.type);
    }
    setOpen(true);
  }, [props.intent, props.canChooseEmployee]);

  // Escape закрывает панель так же, как кнопка «Отмена»: форма — модальное
  // окно, и клавиатурный выход из него ожидаем. Фокус на карточке нужен,
  // чтобы клавиша приходила в диалог, а не оставалась на кнопке в шапке.
  useEffect(() => {
    if (!open) {
      return;
    }
    cardRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open]);

  /**
   * Даты в input[type=date] приходят строками ISO (YYYY-MM-DD), поэтому
   * сравнение строк совпадает с хронологическим и не зависит от часового пояса.
   */
  const datesMissing = !start || !end;
  const periodReversed = Boolean(start && end && end < start);
  const canSubmit = !busy && !datesMissing && !periodReversed;

  if (!open) {
    return (
      <button className="btn btn-sm btn-primary" type="button" onClick={() => setOpen(true)}>
        Новая записка
      </button>
    );
  }

  // Портал в body: верхняя панель имеет backdrop-filter и создаёт
  // containing block, из-за которого position: fixed считался бы от неё,
  // а не от окна — панель снова уезжала бы вверх.
  return createPortal(
    <div
      onClick={() => setOpen(false)}
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(6,14,26,.46)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 120,
        padding: 20
      }}
    >
      <div
        ref={cardRef}
        className="card card-bd"
        role="dialog"
        aria-modal="true"
        aria-label="Новая записка"
        tabIndex={-1}
        onClick={(event) => event.stopPropagation()}
        style={{ minWidth: 320, maxWidth: 520, width: '100%', maxHeight: '86vh', overflowY: 'auto', outline: 'none' }}
      >
        <div className="t-h3 mb-8">Новая записка</div>
        <div style={{ display: 'grid', gap: 8 }}>
          {props.canChooseEmployee && (
            <label className="field">
              <span className="field-label">Сотрудник</span>
              <select
                className="input"
                aria-label="Сотрудник"
                value={employeeId}
                onChange={(event) => setEmployeeId(event.target.value)}
              >
                <option value="">На себя</option>
                {props.employees.map((employee) => (
                  <option key={employee.userId} value={employee.userId}>
                    {employee.fullName}{employee.department ? ' · ' + employee.department : ''}
                  </option>
                ))}
              </select>
              <span className="field-hint">
                {props.employeesLoading
                  ? 'Загрузка списка сотрудников…'
                  : (props.employees.length === 0
                    ? 'Список сотрудников недоступен — записка будет оформлена на вас'
                    : 'Записка уйдёт на визу руководителя этого сотрудника')}
              </span>
            </label>
          )}
          <select className="input" value={type} onChange={(event) => setType(event.target.value as MemoType)}>
            {Object.entries(TYPE_TITLE).map(([value, title]) => (
              <option key={value} value={value}>{title}</option>
            ))}
          </select>
          <div className="row gap-8">
            <input
              className="input"
              type="date"
              value={start}
              aria-label="Дата начала"
              onChange={(event) => setStart(event.target.value)}
            />
            <input
              className="input"
              type="date"
              value={end}
              aria-label="Дата окончания"
              onChange={(event) => setEnd(event.target.value)}
            />
          </div>
          {/* Перевёрнутый период — ошибка формы, а не повод узнать о ней от сервера. */}
          {periodReversed && (
            <div className="t-xs" style={{ color: 'var(--danger)' }}>
              Дата окончания раньше даты начала
            </div>
          )}
          {!periodReversed && datesMissing && (start || end) && (
            <div className="t-xs muted">Укажите обе даты: начало и окончание</div>
          )}
          <input
            className="input"
            placeholder="Причина (необязательно)"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
          <div className="row gap-8">
            <button
              className="btn btn-sm btn-primary"
              type="button"
              disabled={!canSubmit}
              title={periodReversed
                ? 'Дата окончания раньше даты начала'
                : (datesMissing ? 'Укажите период записки' : undefined)}
              onClick={() => {
                if (!canSubmit) {
                  return;
                }
                setBusy(true);
                api.createMemo({
                  type,
                  startDate: start,
                  endDate: end,
                  reason: reason || undefined,
                  employeeId: employeeId ? Number(employeeId) : null
                })
                  .then((created) => {
                    props.onNotice('Записка на ' + created.employeeName
                      + ' создана и отправлена на согласование');
                    props.onCreated();
                    setOpen(false);
                    setStart(''); setEnd(''); setReason(''); setEmployeeId('');
                  })
                  .catch((e: Error) => props.onError(e.message))
                  .finally(() => setBusy(false));
              }}
            >
              {busy ? 'Отправка…' : 'Отправить'}
            </button>
            <button className="btn btn-sm btn-ghost" type="button" onClick={() => setOpen(false)}>
              Отмена
            </button>
          </div>
        </div>
      </div>
    </div>,
    document.body
  );
}
