import { useEffect, useMemo, useState } from 'react';
import { Shell } from '../components/Shell';
import { api, type Me } from '../api';
import { loadMe } from '../access';
import type { BoardTask, EmployeeItem, ProjectBoard, TaskStatus } from '../types';
import { formatDate, formatNumber } from '../format';

const COLUMNS: Array<{ status: TaskStatus; title: string }> = [
  { status: 'TODO', title: 'К выполнению' },
  { status: 'IN_PROGRESS', title: 'В работе' },
  { status: 'REVIEW', title: 'На проверке' },
  { status: 'DONE', title: 'Готово' }
];

const TRANSITION_LABEL: Record<TaskStatus, string> = {
  TODO: 'В очередь',
  IN_PROGRESS: 'В работу',
  REVIEW: 'На проверку',
  DONE: 'Готово'
};

const PRIORITY_LABEL: Record<string, string> = {
  LOW: 'Низкий',
  MEDIUM: 'Средний',
  HIGH: 'Высокий',
  CRITICAL: 'Критичный'
};

const PRIORITY_BADGE: Record<string, string> = {
  LOW: 'badge-outline', MEDIUM: 'badge-info', HIGH: 'badge-warn', CRITICAL: 'badge-danger'
};

/**
 * Доска проекта: четыре колонки по статусам BR-014.
 *
 * Переходы не дублируются в клиенте — сервер отдаёт allowedTransitions для
 * каждой задачи, интерфейс рисует ровно их. Если правило изменится в
 * TaskStatus, кнопки поменяются сами.
 *
 * Права интерфейса повторяют серверные, но не заменяют их: создавать задачу
 * может ADMIN и PM — владелец проекта (TaskService.canCreateTaskIn), менять
 * статус — ADMIN, PM и исполнитель своей задачи. Раньше форма создания
 * показывалась всем, и сотрудник получал 403 уже после нажатия «Создать».
 */
export function ProjectBoardPage({ projectId }: { projectId: number }) {
  const [board, setBoard] = useState<ProjectBoard | null>(null);
  const [employees, setEmployees] = useState<EmployeeItem[]>([]);
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyTask, setBusyTask] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const [assignee, setAssignee] = useState('');
  const [priority, setPriority] = useState('');
  const [query, setQuery] = useState('');
  const [draggingId, setDraggingId] = useState<number | null>(null);
  const [dropTarget, setDropTarget] = useState<TaskStatus | null>(null);

  const resetFilters = () => {
    setAssignee('');
    setPriority('');
    setQuery('');
  };

  const load = () => {
    setError(null);
    return api.project(projectId)
      .then(setBoard)
      .catch((e: Error) => setError(e.message));
  };

  /**
   * Открытие доски всегда начинается с чистых фильтров: иначе выбранный
   * в прошлый раз исполнитель «залипал», и из 15 задач оставалась одна —
   * выглядело как потеря задач. Фильтр живёт только внутри текущего просмотра
   * и явно показан отдельной строкой ниже.
   */
  useEffect(() => {
    setBoard(null);
    setNotice(null);
    resetFilters();
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  useEffect(() => {
    loadMe()
      .then((profile) => {
        setMe(profile);
        /*
          Каталог сотрудников нужен только форме задачи и проверке «моя команда»
          у PM. Сотруднику и HR `/api/v1/employees` закрыт, и безусловный запрос
          давал 403 в консоли на каждой доске — хотя форме его и не показывали.
        */
        if (profile.role === 'ADMIN' || profile.role === 'PM') {
          api.employees({ page: 0, size: 200, search: '', department: '' })
            .then((page) => setEmployees(page.content))
            .catch(() => setEmployees([]));
        }
      })
      .catch(() => setMe(null));
  }, []);

  /**
   * Динамическая фильтрация (FR-035): по исполнителю, приоритету и названию.
   * Фильтр применяется к уже загруженной доске, поэтому работает мгновенно,
   * без обращения к серверу, и счётчики колонок пересчитываются тут же.
   */
  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return (board?.tasks ?? []).filter((task) => {
      if (assignee && String(task.assigneeId ?? '') !== assignee) return false;
      if (priority && task.priority !== priority) return false;
      if (needle && !task.title.toLowerCase().includes(needle)) return false;
      return true;
    });
  }, [board, assignee, priority, query]);

  const byStatus = useMemo(() => {
    const map: Record<TaskStatus, BoardTask[]> = {
      TODO: [], IN_PROGRESS: [], REVIEW: [], DONE: []
    };
    filtered.forEach((task) => map[task.status].push(task));
    return map;
  }, [filtered]);

  const totalByStatus = useMemo(() => {
    const map: Record<TaskStatus, number> = { TODO: 0, IN_PROGRESS: 0, REVIEW: 0, DONE: 0 };
    (board?.tasks ?? []).forEach((task) => { map[task.status] += 1; });
    return map;
  }, [board]);

  const assignees = useMemo(() => {
    const seen = new Map<number, string>();
    (board?.tasks ?? []).forEach((task) => {
      if (task.assigneeId && task.assigneeName) seen.set(task.assigneeId, task.assigneeName);
    });
    return [...seen.entries()];
  }, [board]);

  const isFiltered = Boolean(assignee || priority || query);
  const totalTasks = board?.tasks.length ?? 0;

  /**
   * PM владелец проекта определяется по имени: в Board нет ownerId.
   *
   * HR в список не входит намеренно: серверная проверка
   * {@code TaskService.canCreateTaskIn} разрешает создание только ADMIN и
   * PM-владельцу проекта. Показывать HR кнопку, которая гарантированно
   * вернёт 403, — тот же дефект, что и с сотрудником.
   */
  const isProjectOwner = Boolean(
    me?.role === 'PM' && board?.ownerName && me.fullName === board.ownerName
  );
  const canCreate = me?.role === 'ADMIN' || isProjectOwner;

  /**
   * Кому сервер разрешит смену статуса (TeamAccessService.canModifyTask):
   * ADMIN — любую, PM — задачу своего проекта/команды, сотрудник — только свою.
   * HR и EXEC задачи не меняют, поэтому у них доска строго read-only.
   */
  const canMoveTask = (task: BoardTask): boolean => {
    if (!me) return false;
    if (me.role === 'ADMIN') return true;
    if (me.role === 'PM') {
      // Владелец проекта может двигать любую его задачу. В остальных случаях
      // ориентируемся на свою команду: сервер разрешает PM задачи подчинённых
      // и исполнителей в его проектах, а каталог сотрудников для PM уже сужен.
      return isProjectOwner
        || task.assigneeId === me.id
        || employees.some((employee) => employee.userId === task.assigneeId);
    }
    if (me.role === 'EMPLOYEE') return task.assigneeId != null && task.assigneeId === me.id;
    return false;
  };

  // «Только чтение» показываем, только если на доске действительно нечего
  // менять: сотрудник со своими задачами может двигать их, как и раньше.
  const canEditTasks = (board?.tasks ?? []).some(canMoveTask);

  const move = (task: BoardTask, status: TaskStatus) => {
    if (busyTask != null || !canMoveTask(task) || !task.allowedTransitions.includes(status)) {
      return;
    }
    // Фильтр не должен «съедать» результат перевода: после успешной смены
    // статуса показываем все задачи проекта и говорим об этом в уведомлении.
    const hadFilters = isFiltered;
    setBusyTask(task.id);
    setError(null);
    setNotice(null);
    api.setTaskStatus(task.id, status)
      .then(() => {
        if (hadFilters) resetFilters();
        setNotice(
          `«${task.title}» → ${TRANSITION_LABEL[status]}`
          + (hadFilters ? ' · фильтр сброшен, показаны все задачи' : '')
        );
        load();
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setBusyTask(null));
  };

  const create = (payload: {
    title: string; assigneeId: number | null; priority: string;
    estimateHours: number | null; dueDate: string | null; startDate: string | null;
  }) => {
    setCreating(true);
    setError(null);
    api.createTask(projectId, {
      title: payload.title,
      assigneeId: payload.assigneeId,
      priority: payload.priority,
      estimateHours: payload.estimateHours,
      dueDate: payload.dueDate || null,
      // Без этой строки форма спрашивала плановую дату, но не отправляла её:
      // задача сохранялась без плана, и план-график показывал «план не задан».
      startDate: payload.startDate || null
    })
      .then(() => { setNotice('Задача создана'); load(); })
      .catch((e: Error) => setError(e.message))
      .finally(() => setCreating(false));
  };

  const filterSummary = [
    assignee && ('исполнитель: ' + (assignees.find(([id]) => String(id) === assignee)?.[1] ?? '—')),
    priority && ('приоритет: ' + (PRIORITY_LABEL[priority] ?? priority)),
    query.trim() && ('название: «' + query.trim() + '»')
  ].filter(Boolean).join(' · ');

  return (
    <Shell
      active="projects"
      crumbs={['Работа', board ? board.name : 'Доска']}
      actions={
        <>
          <a className="btn btn-sm btn-outline" href={'#/projects/' + projectId + '/plan'}>План-график</a>
          <button className="btn btn-sm btn-outline" type="button" onClick={load}>Обновить</button>
          <a className="btn btn-sm btn-ghost" href="#/projects">К списку</a>
        </>
      }
    >
      <div className="row" style={{ alignItems: 'flex-start', marginBottom: 16 }}>
        <div>
          <div className="micro mb-8">Доска проекта</div>
          <h1 className="t-hero">{board?.name ?? 'Загрузка…'}</h1>
          <div className="t-sm muted mt-8">
            {board?.ownerName ? 'PM: ' + board.ownerName + ' · ' : ''}
            {board ? board.counts.total + ' задач · готово ' + board.counts.progressPercent + '%' : ''}
          </div>
        </div>
        <div className="spacer" />
        {board && canCreate && <TaskForm employees={employees} busy={creating} onSubmit={create} />}
        {board && me && !canCreate && !canEditTasks && (
          <span
            className="badge badge-neutral"
            title="Создавать задачи может администратор и PM — владелец проекта"
          >
            Только чтение
          </span>
        )}
      </div>

      {error && <div className="card card-bd" style={{ color: 'var(--danger)' }}>{error}</div>}
      {notice && <div className="card card-bd" style={{ color: 'var(--ok)' }}>{notice}</div>}

      <div className="card card-flush mt-16">
        <div className="table-toolbar">
          <div className="searchbox">
            <input
              className="input input-sm"
              placeholder="Название задачи"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
          <div className="spacer" />
          <select
            className="input input-sm"
            style={{ width: 190 }}
            value={assignee}
            onChange={(event) => setAssignee(event.target.value)}
            title="Фильтр по исполнителю"
          >
            <option value="">Все исполнители</option>
            {assignees.map(([id, name]) => (
              <option key={id} value={id}>{name}</option>
            ))}
          </select>
          <select
            className="input input-sm"
            style={{ width: 160 }}
            value={priority}
            onChange={(event) => setPriority(event.target.value)}
            title="Фильтр по приоритету"
          >
            <option value="">Любой приоритет</option>
            <option value="CRITICAL">Критичный</option>
            <option value="HIGH">Высокий</option>
            <option value="MEDIUM">Средний</option>
            <option value="LOW">Низкий</option>
          </select>
          <span className="muted t-xs" style={{ whiteSpace: 'nowrap' }}>
            {isFiltered ? filtered.length + ' из ' + totalTasks : totalTasks + ' задач'}
          </span>
        </div>
      </div>

      {/*
        Явный индикатор фильтра: раньше «Сбросить» появлялась без объяснения,
        и включённый фильтр выглядел как пропавшие задачи.
      */}
      {isFiltered && (
        <div
          className="card card-bd mt-8"
          style={{
            display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap',
            background: 'var(--brand-weak)', borderColor: 'var(--brand-weak-2)'
          }}
        >
          <span className="badge badge-info">Фильтр активен</span>
          <span className="t-sm" style={{ color: 'var(--ink-2)' }}>
            {filterSummary} · показано {filtered.length} из {totalTasks}
          </span>
          <div className="spacer" />
          <button className="btn btn-sm btn-outline" type="button" onClick={resetFilters}>
            Сбросить фильтр
          </button>
        </div>
      )}

      <div className="grid g4 mt-16">
        {COLUMNS.map((column) => {
          const dragged = draggingId != null
            ? (board?.tasks ?? []).find((task) => task.id === draggingId) ?? null
            : null;
          const canDrop = Boolean(
            dragged
            && canMoveTask(dragged)
            && dragged.status !== column.status
            && dragged.allowedTransitions.includes(column.status)
          );
          const isDropTarget = dropTarget === column.status;

          return (
            <div
              key={column.status}
              className="card card-flush"
              onDragOver={(event) => {
                if (!canDrop) return;
                event.preventDefault();
                event.dataTransfer.dropEffect = 'move';
                if (!isDropTarget) setDropTarget(column.status);
              }}
              onDragLeave={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
                  setDropTarget((current) => (current === column.status ? null : current));
                }
              }}
              onDrop={(event) => {
                event.preventDefault();
                if (dragged && canDrop) move(dragged, column.status);
                setDraggingId(null);
                setDropTarget(null);
              }}
              style={{
                outline: isDropTarget ? '2px dashed var(--brand)' : undefined,
                outlineOffset: isDropTarget ? -2 : undefined,
                background: isDropTarget ? 'var(--brand-weak)' : undefined,
                transition: 'background .12s ease'
              }}
            >
              <div className="card-hd">
                <h2 className="t-h3">{column.title}</h2>
                <div className="spacer" />
                <span
                  className="badge badge-neutral"
                  title={isFiltered
                    ? `Показано ${byStatus[column.status].length} из ${totalByStatus[column.status]}`
                    : `${totalByStatus[column.status]} задач`}
                >
                  {byStatus[column.status].length}
                  {isFiltered ? ' / ' + totalByStatus[column.status] : ''}
                </span>
              </div>
              <div className="card-bd" style={{ display: 'grid', gap: 10, minHeight: 120 }}>
                {byStatus[column.status].length === 0 && (
                  <div className="t-xs muted">Пусто</div>
                )}
                {byStatus[column.status].map((task) => {
                  const movable = canMoveTask(task);
                  return (
                    <div
                      key={task.id}
                      className="card card-bd"
                      draggable={movable && busyTask !== task.id}
                      onDragStart={(event) => {
                        event.dataTransfer.setData('text/plain', String(task.id));
                        event.dataTransfer.effectAllowed = 'move';
                        setDraggingId(task.id);
                      }}
                      onDragEnd={() => {
                        setDraggingId(null);
                        setDropTarget(null);
                      }}
                      title={movable ? 'Перетащите карточку в другую колонку' : undefined}
                      style={{
                        boxShadow: 'var(--sh-xs)',
                        cursor: movable ? 'grab' : 'default',
                        opacity: draggingId === task.id ? 0.5 : 1
                      }}
                    >
                      <div style={{ fontWeight: 600, fontSize: 13 }}>{task.title}</div>
                      <div className="row t-xs muted mt-4" style={{ gap: 8, flexWrap: 'wrap' }}>
                        {task.priority && (
                          <span className={'badge ' + (PRIORITY_BADGE[task.priority] ?? 'badge-outline')}>
                            {task.priority}
                          </span>
                        )}
                        {task.assigneeName && <span>{task.assigneeName}</span>}
                        {task.dueDate && <span>до {formatDate(task.dueDate)}</span>}
                        {task.estimateHours != null && <span>{formatNumber(task.estimateHours, 0)} ч</span>}
                      </div>

                      {movable && task.allowedTransitions.length > 0 && (
                        <div className="row mt-8" style={{ gap: 6, flexWrap: 'wrap' }}>
                          {task.allowedTransitions.map((target) => (
                            <button
                              key={target}
                              className="btn btn-sm btn-outline"
                              type="button"
                              disabled={busyTask === task.id}
                              onClick={() => move(task, target)}
                            >
                              {TRANSITION_LABEL[target]}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </Shell>
  );
}

/** Форма создания задачи: раскрывается по кнопке, чтобы не занимать экран. */
function TaskForm(props: {
  employees: EmployeeItem[];
  busy: boolean;
  onSubmit: (payload: {
    title: string; assigneeId: number | null; priority: string;
    estimateHours: number | null; dueDate: string | null; startDate: string | null;
  }) => void;
}) {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [assignee, setAssignee] = useState('');
  const [priority, setPriority] = useState('MEDIUM');
  const [estimate, setEstimate] = useState('');
  const [startAt, setStartAt] = useState('');
  const [due, setDue] = useState('');

  if (!open) {
    return (
      <button className="btn btn-sm btn-primary" type="button" onClick={() => setOpen(true)}>
        Новая задача
      </button>
    );
  }

  return (
    <div className="card card-bd" style={{ minWidth: 320 }}>
      <div className="t-h3 mb-8">Новая задача</div>
      <div style={{ display: 'grid', gap: 8 }}>
        <input
          className="input"
          placeholder="Название"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
        />
        <select className="input" value={assignee} onChange={(event) => setAssignee(event.target.value)}>
          <option value="">Без исполнителя</option>
          {props.employees.map((employee) => (
            <option key={employee.userId} value={employee.userId}>{employee.fullName}</option>
          ))}
        </select>
        <div className="row gap-8">
          <select className="input" value={priority} onChange={(event) => setPriority(event.target.value)}>
            <option value="LOW">Низкий</option>
            <option value="MEDIUM">Средний</option>
            <option value="HIGH">Высокий</option>
            <option value="CRITICAL">Критичный</option>
          </select>
          <input
            className="input"
            type="number"
            placeholder="Часы"
            value={estimate}
            onChange={(event) => setEstimate(event.target.value)}
          />
        </div>
        <label className="t-xs muted">Срок (дедлайн)</label>
        <input
          className="input"
          type="date"
          value={due}
          onChange={(event) => setDue(event.target.value)}
        />
        <label className="t-xs muted">Плановая дата старта</label>
        <input
          className="input"
          type="date"
          value={startAt}
          onChange={(event) => setStartAt(event.target.value)}
        />
        <div className="row gap-8">
          <button
            className="btn btn-sm btn-primary"
            type="button"
            disabled={props.busy || !title.trim()}
            onClick={() => {
              props.onSubmit({
                title: title.trim(),
                assigneeId: assignee ? Number(assignee) : null,
                priority,
                estimateHours: estimate ? Number(estimate) : null,
                startDate: startAt || null,
                dueDate: due || null
              });
              setTitle('');
              setEstimate('');
              setDue('');
              setOpen(false);
            }}
          >
            {props.busy ? 'Создание…' : 'Создать'}
          </button>
          <button className="btn btn-sm btn-ghost" type="button" onClick={() => setOpen(false)}>
            Отмена
          </button>
        </div>
      </div>
    </div>
  );
}
