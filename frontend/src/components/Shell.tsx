import { useEffect, useRef, useState } from 'react';
import { NAV_ICONS } from '../icons';
import { loadMe } from '../access';

export type Screen =
  | 'me'
  | 'overview' | 'risk' | 'employees' | 'admin' | 'projects' | 'memos'
  | 'surveys' | 'onboarding' | 'skills' | 'documents' | 'analytics' | 'adminUsers'
  | 'journey'
  | 'hrDesk' | 'timesheet'
  | 'surveyBuilder' | 'portalManage' | 'directory'
  | 'vacations'
  | 'hiring'
  | 'skillsManage' | 'myDay'
  | 'documentsSignature'
  | 'exec';

interface NavChild {
  title: string;
  /** hash-маршрут подпункта */
  route: string;
  /**
   * Экран, который открывает доступ к подпункту. По умолчанию совпадает
   * с route; нужен там, где адрес вложенный, а права выданы на раздел
   * (`#/documents/inbox` живёт под экраном «Документы»).
   */
  requires?: string;
}

interface NavItem {
  title: string;
  /** ключ иконки — совпадает с title в прототипе (см. icons.ts) */
  icon: string;
  /** hash-маршрут; не задан — раздел ещё не перенесён в новый клиент */
  route?: string;
  /** вложенные пункты: секция раскрывается шевроном, как в прототипе */
  children?: NavChild[];
}

interface NavGroup {
  label: string;
  items: NavItem[];
}

/**
 * Состав меню: группы и пункты.
 *
 * <p>Пункт меню, H1 страницы и вторая половина крошки называются одинаково.
 * «Сотрудники» — кадровый учёт, «Справочник» ниже — контакты; различие
 * объяснено на самих экранах. «Администрирование прогнозов» — то же имя, что
 * в {@code RoleScreens}: экран настраивает пороги, а не пользователей.
 */
const GROUPS: NavGroup[] = [
  {
    label: 'Люди',
    items: [
      { title: 'Обзор', icon: 'Обзор компании', route: '#/overview' },
      { title: 'Мой день', icon: 'Обзор компании', route: '#/my-day' },
      { title: 'Мой путь', icon: 'Кадровый процесс', route: '#/journey' },
      { title: 'Сотрудники', icon: 'Кадровый процесс', route: '#/employees' },
      { title: 'Пульт HR', icon: 'Кадровый процесс', route: '#/hr-desk' },
      { title: 'Табель', icon: 'Кадровый процесс', route: '#/timesheet' },
      { title: 'Отпуска', icon: 'Кадровый процесс', route: '#/vacations' },
      {
        title: 'Портал',
        icon: 'Портал онбординга',
        route: '#/onboarding',
        children: [
          { title: 'Портал онбординга', route: '#/onboarding' },
          { title: 'Справочник', route: '#/directory' },
          { title: 'Управление порталом', route: '#/portal/manage' }
        ]
      },
      { title: 'Опросы', icon: 'Опросы и благополучие', route: '#/surveys' },
      { title: 'Конструктор опросов', icon: 'Опросы и благополучие', route: '#/surveys/builder' },
      { title: 'Записки', icon: 'Служебные записки', route: '#/memos' }
    ]
  },
  {
    label: 'Работа',
    items: [
      { title: 'Найм', icon: 'Кадровый процесс', route: '#/hiring' },
      { title: 'Проекты', icon: 'Управление проектами', route: '#/projects' },
      { title: 'Аналитика', icon: 'Управление проектами', route: '#/analytics' },
      { title: 'Сводка для руководства', icon: 'Обзор компании', route: '#/exec' },
      {
        title: 'Риски увольнений',
        icon: 'Прогноз увольнений',
        route: '#/risk',
        children: [
          { title: 'Радар рисков', route: '#/risk', requires: '#/risk' },
          { title: 'ML-модель', route: '#/model', requires: '#/risk' },
          { title: 'Симулятор удержания', route: '#/simulate', requires: '#/risk' }
        ]
      },
      {
        title: 'Документы',
        icon: 'Документооборот',
        route: '#/documents',
        children: [
          { title: 'Реестр и архив', route: '#/documents' },
          { title: 'Входящие и маршруты', route: '#/documents/inbox', requires: '#/documents' },
          { title: 'На подпись', route: '#/documents/signature' }
        ]
      }
    ]
  },
  {
    label: 'Система',
    items: [
      { title: 'ИИ-скиллы', icon: 'AI Skill Hub', route: '#/skills' },
      { title: 'Управление каталогом', icon: 'AI Skill Hub', route: '#/skills/manage' },
      { title: 'Администрирование прогнозов', icon: 'Администрирование', route: '#/admin' },
      { title: 'Пользователи', icon: 'Администрирование', route: '#/admin/users' }
    ]
  }
];

/**
 * Совпадает ли адрес с маршрутом пункта.
 *
 * <p>Точное совпадение или вложенный адрес: `#/documents/5` относится
 * к «Реестру и архиву», `#/risk/12` — к радару рисков.
 */
function matchesRoute(route: string, hash: string): boolean {
  if (route === '#/') {
    return hash === '#/' || hash === '' || hash === '#';
  }
  return hash === route || hash.startsWith(route + '/') || hash.startsWith(route + '?');
}

interface Me {
  id: number;
  fullName: string;
  role: string;
  screens?: Array<{ id: string; title: string; route: string; group: string }>;
}

/** Боковая навигация и верхняя панель — общий каркас всех экранов. */
export function Shell(props: {
  active: Screen;
  crumbs: [string, string];
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  const { active, crumbs, actions, children } = props;
  const hash = (typeof window !== 'undefined' ? window.location.hash : '') || '#/';
  const [me, setMe] = useState<Me | null>(null);
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({});
  const [userHover, setUserHover] = useState(false);

  /** Меню строится по списку с сервера: клиент не дублирует правила доступа. */
  const allowedRoutes = me?.screens?.map((s) => s.route);
  const groups = allowedRoutes
    ? GROUPS.map((group) => ({
        ...group,
        items: group.items
          .map((item) => ({
            ...item,
            children: item.children?.filter((child) => allowedRoutes.includes(child.requires ?? child.route))
          }))
          .filter((item) => (!item.route || allowedRoutes.includes(item.route))
            || (item.children?.length ?? 0) > 0)
      })).filter((group) => group.items.length > 0)
    : GROUPS;

  /**
   * Активный подпункт — самый длинный совпавший маршрут: `#/documents/inbox`
   * точнее, чем `#/documents`, и подсвечиваться должен он, а не «Реестр».
   */
  let activeChildRoute: string | null = null;
  for (const group of groups) {
    for (const item of group.items) {
      for (const child of item.children ?? []) {
        if (matchesRoute(child.route, hash)
          && (!activeChildRoute || child.route.length > activeChildRoute.length)) {
          activeChildRoute = child.route;
        }
      }
    }
  }

  useEffect(() => {
    // Тот же кэш, что и у проверки прав в App: профиль запрашивается один раз
    // на сессию, а не отдельно меню и отдельно маршрутом.
    loadMe().then(setMe).catch(() => setMe(null));
  }, []);

  // Группа с активным подпунктом раскрыта: свёрнутой её мог оставить пользователь.
  useEffect(() => {
    setOpenGroups((prev) => {
      let changed = false;
      const next = { ...prev };
      groups.forEach((group) => group.items.forEach((item) => {
        const childActive = (item.children ?? []).some((child) => matchesRoute(child.route, hash));
        if (childActive && next[item.title] === false) {
          next[item.title] = true;
          changed = true;
        }
      }));
      return changed ? next : prev;
    });
  }, [hash, me]);

  const ROUTES: Record<Screen, string> = {
    me: '#/me',
    analytics: '#/analytics',
    adminUsers: '#/admin/users',
    journey: '#/journey',
    hrDesk: '#/hr-desk',
    timesheet: '#/timesheet',
    surveyBuilder: '#/surveys/builder',
    portalManage: '#/portal/manage',
    directory: '#/directory',
    vacations: '#/vacations',
    hiring: '#/hiring',
    skillsManage: '#/skills/manage',
    myDay: '#/my-day',
    documentsSignature: '#/documents/signature',
    exec: '#/exec',
    overview: '#/overview',
    risk: '#/risk',
    employees: '#/employees',
    admin: '#/admin',
    projects: '#/projects',
    memos: '#/memos',
    surveys: '#/surveys',
    onboarding: '#/onboarding',
    skills: '#/skills',
    documents: '#/documents'
  };
  const routeFor = (screen: Screen) => ROUTES[screen];

  /**
   * Выход из системы.
   *
   * <p>Spring Security 6 принимает только POST /logout и только с CSRF-токеном
   * (GET вернул бы 404, запрос без токена — 403). Токен берём так же, как это
   * делает {@code api.ts}: маскированное значение из cookie подставить нельзя.
   */
  const logout = async () => {
    try {
      const token = await fetch('/api/v1/csrf', { credentials: 'same-origin' })
        .then((response) => response.json());
      await fetch('/logout', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { [token.headerName]: token.token }
      });
    } catch {
      // Сеть могла отвалиться уже после выхода на сервере: в любом случае
      // уводим на форму входа, чтобы сессия не осталась «открытой» на экране.
    }
    window.location.assign('/login?logout');
  };

  /**
   * Что ищет поле «Поиск» в сайдбаре: только пункты собранного меню.
   *
   * <p>Индекс строится из того же отфильтрованного списка, поэтому поиск не
   * может предложить раздел, которого у роли нет: право фильтруется сервером
   * до того, как пункт попал в {@code GROUPS}.
   */
  const searchEntries = groups.flatMap((group) => {
    const items = group.items
      .filter((item) => Boolean(item.route))
      .map((item) => ({ title: item.title, route: item.route as string, group: group.label }));
    const children = group.items.flatMap((item) => (item.children ?? []).map((child) => ({
      title: child.title,
      route: child.route,
      group: group.label,
      parent: item.title
    })));
    return [...items, ...children];
  });

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sb-head">
          {/*
            Логотип ведёт на корень `#/`, а не на `#/overview`: корень сам
            выбирает стартовую страницу по правам (обзор для управленческих
            ролей, кабинет для сотрудника). Раньше ссылка была жёстко на обзор,
            и сотрудник, нажав логотип, попадал на экран с чужими нулями.
          */}
          <a className="sb-brand" href="#/" title="StaffSense — на главную">
            <span className="mark">S</span>
            <span className="nm">StaffSense</span>
          </a>
          <NotificationBell />
        </div>

        {/*
          Поиск по разделам. Раньше здесь стояла кнопка-заглушка с подписью
          «Поиск появится позже»: она занимала центр сайдбара и ничего не
          делала. Теперь это поле, которое фильтрует пункты текущего меню
          (уже отфильтрованного по правам) и ведёт на выбранный раздел.
        */}
        <NavSearch entries={searchEntries} />

        {/*
          Навигация скроллится внутри себя: при невысоком окне (≈800px)
          пункты уходили под блок профиля, и клики попадали в футер,
          а не в «ИИ-скиллы»/«Управление каталогом». minHeight: 0 обязателен —
          иначе flex-ребёнок не даёт себя сжать и снова переполняет сайдбар.
        */}
        <nav
          className="sb-nav"
          style={{
            flex: '1 1 auto',
            minHeight: 0,
            overflowY: 'auto',
            overflowX: 'hidden',
            scrollbarWidth: 'thin'
          }}
        >
          {groups.map((group) => (
            <div className="sb-group" key={group.label}>
              <div className="sb-group-label">{group.label}</div>
              {group.items.map((item) => {
                const children = item.children ?? [];
                const hasChildren = children.length > 0;
                const childActive = children.some((child) => child.route === activeChildRoute);
                const isActive = item.route === routeFor(active) || childActive;
                const isOpen = openGroups[item.title] ?? childActive;
                const icon = NAV_ICONS[item.icon] ?? '';
                const className = 'sb-item' + (isActive ? ' is-active' : '') + (item.route ? '' : ' is-todo');

                if (!item.route) {
                  return (
                    <a
                      key={item.title}
                      className={className}
                      href="#"
                      title="Раздел ещё не перенесён в новый клиент"
                      onClick={(event) => event.preventDefault()}
                    >
                      <span className="ico" dangerouslySetInnerHTML={{ __html: icon }} />
                      <span>{item.title}</span>
                    </a>
                  );
                }

                return (
                  <div key={item.title}>
                    <a
                      className={className}
                      href={item.route}
                      title={item.title}
                      aria-expanded={hasChildren ? isOpen : undefined}
                      onClick={hasChildren
                        ? () => setOpenGroups((prev) => ({ ...prev, [item.title]: !isOpen }))
                        : undefined}
                    >
                      <span className="ico" dangerouslySetInnerHTML={{ __html: icon }} />
                      <span>{item.title}</span>
                      {hasChildren && (
                        <span
                          aria-hidden="true"
                          title={isOpen ? 'Свернуть' : 'Развернуть'}
                          style={{
                            marginLeft: 'auto',
                            fontSize: 9,
                            lineHeight: 1,
                            opacity: .6,
                            transition: 'transform .15s ease',
                            transform: isOpen ? 'rotate(90deg)' : 'none'
                          }}
                        >
                          ▶
                        </span>
                      )}
                    </a>

                    {hasChildren && isOpen && (
                      <div className="sb-sub">
                        {children.map((child) => (
                          <a
                            key={child.title}
                            className={'sb-subitem' + (child.route === activeChildRoute ? ' is-on' : '')}
                            href={child.route}
                          >
                            <span className="dot" />
                            <span className="truncate">{child.title}</span>
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          ))}
        </nav>

        {me && (
          <div className="sb-foot" style={{ flex: 'none' }}>
            {/*
              «Мой кабинет» убран из списка пунктов меню: личная страница
              открывается кликом по своему блоку, как в прототипе. Кнопка
              «Выйти» остаётся отдельной — вложенный button недопустим,
              поэтому это два соседних элемента.
            */}
            <a
              className={'sb-user' + (active === 'me' ? ' is-active' : '')}
              href="#/me"
              title="Открыть мой кабинет"
              aria-current={active === 'me' ? 'page' : undefined}
              onMouseEnter={() => setUserHover(true)}
              onMouseLeave={() => setUserHover(false)}
              style={{
                cursor: 'pointer',
                borderRadius: 8,
                padding: 4,
                margin: -4,
                background: active === 'me' || userHover ? 'rgba(255, 255, 255, .08)' : undefined,
                transition: 'background .15s ease'
              }}
            >
              <div className="ava ava-sm ava-1">{initials(me.fullName)}</div>
              <div style={{ minWidth: 0 }}>
                <div style={{ color: '#fff', fontWeight: 600, fontSize: 12.5, lineHeight: 1.3 }}>
                  {me.fullName}
                </div>
                <div style={{ color: 'var(--navy-ink-2)', fontSize: 11.4 }}>{me.role}</div>
              </div>
            </a>
            <button
              className="btn btn-sm btn-ghost"
              type="button"
              title="Выйти из системы"
              onClick={logout}
              style={{ flex: 'none' }}
            >
              Выйти
            </button>
          </div>
        )}
      </aside>

      <div className="main">
        <header className="topbar">
          <div className="crumbs">
            <span>{crumbs[0]}</span>
            <span className="sep">/</span>
            <span className="here">{crumbs[1]}</span>
          </div>
          <div className="topbar-tools">{actions}</div>
        </header>
        <main className="page">{children}</main>
      </div>
    </div>
  );
}

function initials(fullName: string): string {
  return fullName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join('');
}

/** Пункт меню в индексе поиска: подпись, адрес и откуда он взялся. */
interface SearchEntry {
  title: string;
  route: string;
  group: string;
  /** Родительский пункт для подпункта: «На подпись» → «Документы». */
  parent?: string;
}

/**
 * Поиск по разделам вместо кнопки-обманки.
 *
 * <p>Ищет по названиям пунктов и подпунктов уже собранного меню, показывает
 * до восьми совпадений и переходит по выбранному адресу. Подсказка «Ctrl K»
 * теперь правда: сочетание фокусирует поле. Данные не запрашиваются — индекс
 * тот же список, по которому нарисовано меню, поэтому поиск не может открыть
 * раздел, закрытый роли.
 */
function NavSearch(props: { entries: SearchEntry[] }) {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [hovered, setHovered] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        inputRef.current?.focus();
        setOpen(true);
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, []);

  // Клик мимо поля убирает список: подсказка не должна висеть поверх меню.
  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', onPointerDown);
    return () => document.removeEventListener('mousedown', onPointerDown);
  }, [open]);

  const needle = query.trim().toLowerCase();
  const matches = needle === '' ? [] : props.entries
    .filter((entry) => entry.title.toLowerCase().includes(needle)
      || (entry.parent ?? '').toLowerCase().includes(needle))
    .slice(0, 8);

  const go = (route: string) => {
    setQuery('');
    setOpen(false);
    setHovered(null);
    window.location.hash = route;
  };

  const clear = () => {
    setQuery('');
    setHovered(null);
    inputRef.current?.focus();
  };

  return (
    <div ref={boxRef} style={{ position: 'relative', flex: 'none' }}>
      <div className="sb-search" style={{ cursor: 'text', paddingRight: 6 }}>
        <input
          ref={inputRef}
          type="search"
          value={query}
          placeholder="Поиск по разделам"
          aria-label="Поиск по разделам"
          onChange={(event) => { setQuery(event.target.value); setOpen(true); }}
          onFocus={() => setOpen(true)}
          onKeyDown={(event) => {
            if (event.key === 'Escape') {
              setQuery('');
              setOpen(false);
              inputRef.current?.blur();
            }
            if (event.key === 'Enter' && matches.length > 0) {
              event.preventDefault();
              go(matches[0].route);
            }
          }}
          style={{
            flex: 1,
            minWidth: 0,
            border: 0,
            outline: 'none',
            background: 'transparent',
            color: '#fff',
            font: 'inherit',
            fontSize: 12,
            padding: 0
          }}
        />
        {query === ''
          ? <span className="kbd">Ctrl K</span>
          : (
            <button
              type="button"
              onClick={clear}
              title="Очистить поиск"
              aria-label="Очистить поиск"
              style={{
                border: 0,
                background: 'none',
                color: 'rgba(255, 255, 255, .62)',
                cursor: 'pointer',
                fontSize: 12,
                lineHeight: 1,
                padding: 2
              }}
            >
              ✕
            </button>
          )}
      </div>

      {open && needle !== '' && (
        <div
          className="card card-flush"
          style={{ marginTop: -6, marginBottom: 12, maxHeight: 250, overflowY: 'auto' }}
        >
          <div className="card-bd" style={{ padding: 6 }}>
            {matches.length === 0 && (
              <div className="t-xs muted" style={{ padding: '6px 8px' }}>
                Ничего не найдено — раздел не входит в вашу роль
              </div>
            )}
            {matches.map((entry) => {
              const key = (entry.parent ? entry.parent + '/' : '') + entry.title;
              return (
                <a
                  key={key}
                  className="t-sm"
                  href={entry.route}
                  onMouseEnter={() => setHovered(key)}
                  onMouseLeave={() => setHovered(null)}
                  onClick={(event) => { event.preventDefault(); go(entry.route); }}
                  style={{
                    display: 'block',
                    padding: '7px 8px',
                    borderRadius: 6,
                    color: 'var(--ink)',
                    textDecoration: 'none',
                    background: hovered === key ? 'var(--surface-2)' : undefined
                  }}
                >
                  {entry.title}
                  <span className="t-xs muted"> · {entry.parent ?? entry.group}</span>
                </a>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Колокол уведомлений.
 *
 * Внутрисистемные уведомления вместо отсутствующей рассылки: подпись,
 * визы, просрочки. Счётчик и список приходят с сервера, прочтение
 * отмечается там же — клиент не хранит состояние.
 */
function NotificationBell() {
  const [items, setItems] = useState<Array<{
    id: number; typeTitle: string; title: string; message: string | null;
    link: string | null; readAt: string | null; createdAt: string;
  }>>([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);

  const load = () => {
    fetch('/api/v1/notifications?size=8', { credentials: 'same-origin' })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((page) => { setItems(page.content ?? []); setUnread(page.unread ?? 0); })
      .catch(() => { setItems([]); setUnread(0); });
  };

  useEffect(load, []);

  const markRead = async (id: number) => {
    const token = await fetch('/api/v1/csrf', { credentials: 'same-origin' }).then((r) => r.json());
    await fetch('/api/v1/notifications/' + id + '/read', {
      method: 'POST', credentials: 'same-origin',
      headers: { [token.headerName]: token.token }
    }).catch(() => null);
    load();
  };

  return (
    <div className="sb-bell">
      <button
        className="btn btn-sm btn-ghost"
        type="button"
        title="Уведомления"
        onClick={() => setOpen(!open)}
      >
        Уведомления{unread > 0 ? ' · ' + unread : ''}
      </button>

      {open && (
        <div className="card card-flush" style={{ position: 'absolute', zIndex: 60, width: 320, marginTop: 6 }}>
          <div className="card-hd"><h2 className="t-h3">Уведомления</h2></div>
          <div className="card-bd">
            {items.length === 0 && <div className="t-sm muted">Пока пусто</div>}
            {items.map((item) => (
              <div key={item.id} style={{ padding: '6px 0', borderBottom: '1px solid var(--line)' }}>
                <div className="t-xs muted">{item.typeTitle}</div>
                <div className="t-sm">
                  {item.link
                    ? <a href={item.link} onClick={() => markRead(item.id)}>{item.title}</a>
                    : item.title}
                </div>
                {item.message && <div className="t-xs muted">{item.message}</div>}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}