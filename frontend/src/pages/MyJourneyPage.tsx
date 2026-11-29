import { useEffect, useState } from 'react';
import { Shell } from '../components/Shell';
import { journeyApi } from '../journey-api';
import type { Me, MyMeeting } from '../journey-api';
import type { Memo } from '../types';
import { formatDate, formatShortDateTime } from '../format';

const MEETING_BADGE: Record<string, string> = {
  PLANNED: 'badge-warn',
  COMPLETED: 'badge-ok',
  CANCELLED: 'badge-neutral',
  RESCHEDULED: 'badge-info'
};

const MEMO_BADGE: Record<string, string> = {
  DRAFT: 'badge-neutral',
  PENDING_PM: 'badge-warn',
  PENDING_HR: 'badge-info',
  APPROVED: 'badge-ok',
  REJECTED: 'badge-danger',
  CANCELLED: 'badge-neutral'
};

/**
 * «Мой путь» — вспомогательный личный экран: история.
 *
 * <p>Главный личный экран — «Мой кабинет» (`#/me`): там числа и то, чего от
 * человека ждут. «Мой день» — только сегодняшнее. Здесь остаётся то, чего нет
 * ни там, ни там: прошедшие и будущие встречи 1:1 и поданные записки.
 *
 * <p>Раньше экран повторял KPI кабинета, его профиль и онбординг, поэтому три
 * личных экрана выглядели одинаково. Профиль, счётчики и чек-лист убраны —
 * они живут на главном экране.
 *
 * <p>Своих правил доступа экран не заводит — только показывает то, что вернул
 * сервер (у EMPLOYEE это его собственные данные).
 */
export function MyJourneyPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [meetings, setMeetings] = useState<MyMeeting[]>([]);
  const [memos, setMemos] = useState<Memo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);

    Promise.allSettled([
      journeyApi.me(),
      journeyApi.myMeetings(),
      journeyApi.memos()
    ]).then(([meResult, meetingsResult, memosResult]) => {
      if (!alive) return;

      if (meResult.status === 'fulfilled') setMe(meResult.value);
      if (meetingsResult.status === 'fulfilled') setMeetings(meetingsResult.value);
      if (memosResult.status === 'fulfilled') setMemos(memosResult.value);

      // Профиль — обязательная часть экрана: без него дальше показывать нечего.
      if (meResult.status === 'rejected') {
        setError(meResult.reason instanceof Error ? meResult.reason.message : 'Не удалось загрузить профиль');
      }
      setLoading(false);
    });

    return () => { alive = false; };
  }, [refreshKey]);

  const latestMemos = memos.slice(0, 5);

  return (
    <Shell
      active="journey"
      crumbs={['Люди', 'Мой путь']}
      actions={
        <>
          <a className="btn btn-sm btn-ghost" href="#/me">Мой кабинет</a>
          <a className="btn btn-sm btn-ghost" href="#/my-day">Мой день</a>
          <button className="btn btn-sm btn-outline" type="button" onClick={() => setRefreshKey((key) => key + 1)}>
            Обновить
          </button>
        </>
      }
    >
      <div className="row" style={{ alignItems: 'flex-start', marginBottom: 20 }}>
        <div>
          <div className="micro mb-8">Личный кабинет · история</div>
          <h1 className="t-hero">Мой путь</h1>
          <div className="t-sm muted mt-8">
            {me ? [me.fullName, me.position, me.department].filter(Boolean).join(' · ') : 'загрузка…'}
          </div>
          <div className="t-xs muted mt-4">
            История: встречи 1:1 и поданные записки. Сегодняшнее — в «Моём дне»,
            задачи и онбординг — в «Моём кабинете».
          </div>
        </div>
        <div className="spacer" />
        {me && <span className="badge badge-outline">{me.role}</span>}
      </div>

      {error && <div className="card card-bd" style={{ color: 'var(--danger)', marginBottom: 16 }}>{error}</div>}

      <div className="grid" style={{ gap: 16 }}>
        <div className="card card-flush">
          <div className="card-hd">
            <h2 className="t-h3">Мои встречи 1:1</h2>
            <div className="spacer" />
            <span className="badge badge-neutral">{meetings.length}</span>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Когда</th>
                  <th>С кем</th>
                  <th>Моя роль</th>
                  <th>Статус</th>
                </tr>
              </thead>
              <tbody>
                {loading && <tr><td colSpan={4} className="muted" style={{ padding: 20 }}>Загрузка…</td></tr>}
                {!loading && meetings.length === 0 && (
                  <tr>
                    <td colSpan={4} className="muted" style={{ padding: 20 }}>
                      Встреч пока нет — руководитель назначит их при планировании.
                    </td>
                  </tr>
                )}
                {meetings.map((meeting) => (
                  <MeetingRow key={meeting.id} meeting={meeting} />
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card card-flush">
          <div className="card-hd">
            <h2 className="t-h3">Мои последние записки</h2>
            <div className="spacer" />
            <a className="btn btn-sm btn-ghost" href="#/memos">Открыть раздел →</a>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr><th>Тип</th><th>Период</th><th>Статус</th></tr>
              </thead>
              <tbody>
                {loading && <tr><td colSpan={3} className="muted" style={{ padding: 20 }}>Загрузка…</td></tr>}
                {!loading && latestMemos.length === 0 && (
                  <tr><td colSpan={3} className="muted" style={{ padding: 20 }}>Записок нет — можно создать в разделе «Записки».</td></tr>
                )}
                {latestMemos.map((memo) => (
                  <tr key={memo.id}>
                    <td><span className="t-main">{memo.typeTitle}</span></td>
                    <td className="muted t-xs">{formatDate(memo.startDate)} — {formatDate(memo.endDate)}</td>
                    <td>
                      <span className={'badge ' + (MEMO_BADGE[memo.status] ?? 'badge-neutral')}>
                        {memo.statusTitle}
                      </span>
                      {memo.rejectionReason && (
                        <div className="t-xs muted mt-4">Причина: {memo.rejectionReason}</div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Shell>
  );
}

function MeetingRow(props: { meeting: MyMeeting }) {
  const { meeting } = props;
  const withWhom = meeting.myRole === 'MANAGER' ? meeting.employeeName : meeting.managerName;

  return (
    <tr>
      <td>
        <div className="t-main">{formatShortDateTime(meeting.scheduledAt)}</div>
        <div className="sub">{meeting.upcoming ? 'впереди' : 'в прошлом'}</div>
      </td>
      <td>
        <div className="t-main">{withWhom}</div>
        {meeting.notes && <div className="sub truncate" style={{ maxWidth: 260 }}>{meeting.notes}</div>}
      </td>
      <td className="muted t-xs">{meeting.myRole === 'MANAGER' ? 'руководитель' : 'сотрудник'}</td>
      <td>
        <span className={'badge ' + (MEETING_BADGE[meeting.status] ?? 'badge-neutral')}>
          {meeting.statusTitle}
        </span>
        {meeting.missed && <span className="badge badge-danger" style={{ marginLeft: 6 }}>пропущена</span>}
      </td>
    </tr>
  );
}
