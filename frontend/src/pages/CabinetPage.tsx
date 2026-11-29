import { useEffect, useState } from 'react';
import { Shell } from '../components/Shell';
import { api } from '../api';
import { rememberSurveyIntent } from '../intent';
import type { Checklist, Memo, SurveyItem } from '../types';
import type { Me } from '../api';


/**
 * «Мой кабинет» — главный личный экран сотрудника.
 *
 * Собирается из уже существующих API, которые для роли EMPLOYEE отдают
 * только его собственные данные: опросы, записки, прогресс онбординга.
 * Своего эндпоинта не заводим — иначе сервер повторял бы выборки и правила,
 * которые уже есть в модулях.
 *
 * <p>Личных экранов три, и главный — этот: здесь числа и то, чего от человека
 * ждут. «Мой день» показывает только сегодняшнее (расписание, остаток
 * отпуска), «Мой путь» — историю встреч и записок. Раньше все три показывали
 * один и тот же набор KPI и было непонятно, какой из них «мой».
 */
export function CabinetPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [surveys, setSurveys] = useState<SurveyItem[]>([]);
  const [memos, setMemos] = useState<Memo[]>([]);
  const [checklist, setChecklist] = useState<Checklist | null>(null);

  useEffect(() => {
    api.me().then(setMe).catch(() => setMe(null));
    api.surveys().then(setSurveys).catch(() => setSurveys([]));
    api.memos().then(setMemos).catch(() => setMemos([]));
    api.onboardingChecklist().then(setChecklist).catch(() => setChecklist(null));
  }, []);

  const pendingSurveys = surveys.filter((s) => !s.alreadyTaken && s.status === 'ACTIVE');
  /**
   * Список записок переехал в «Мой путь» (история) и «Мой день» (что в работе).
   * На главном экране остаётся счётчик: он отвечает «сколько у меня», а не
   * повторяет чужой экран целиком.
   */
  const memosInWork = memos.filter(
    (memo) => memo.status === 'DRAFT' || memo.status === 'PENDING_PM' || memo.status === 'PENDING_HR');
  /** «Мой путь» есть не у всех ролей: ссылку показываем по списку экранов. */
  const canOpenJourney = me?.screens?.some((screen) => screen.id === 'journey') ?? false;

  return (
    <Shell
      active="me"
      crumbs={['Люди', 'Мой кабинет']}
      actions={
        <>
          <a className="btn btn-sm btn-outline" href="#/my-day">Мой день →</a>
          {canOpenJourney && <a className="btn btn-sm btn-ghost" href="#/journey">Мой путь →</a>}
        </>
      }
    >
      <div className="row" style={{ alignItems: 'flex-start', marginBottom: 20 }}>
        <div>
          <div className="micro mb-8">Личный кабинет · сотрудник</div>
          <h1 className="t-hero">Мой кабинет</h1>
          <div className="t-sm muted mt-8">
            {me
              ? [me.fullName, me.position, me.department].filter(Boolean).join(' · ')
              : 'загрузка…'}
          </div>
          <div className="t-xs muted mt-4">
            Главный экран: что от вас ждут. Расписание и отпуск — в «Моём дне»,
            история встреч и записок — в «Моём пути».
          </div>
        </div>
        <div className="spacer" />
        {me && <span className="badge badge-outline">{me.role}</span>}
      </div>

      <div className="grid g4">
        <div className="kpi">
          <div className="kpi-top"><span className="kpi-label">Опросы к прохождению</span></div>
          <div className="kpi-val">{pendingSurveys.length}</div>
          <div className="kpi-foot"><span>активные, ещё не пройдены</span></div>
        </div>
        <div className="kpi">
          <div className="kpi-top"><span className="kpi-label">Мои записки</span></div>
          <div className="kpi-val">{memos.length}</div>
          <div className="kpi-foot"><span>за всё время · в работе {memosInWork.length}</span></div>
        </div>
        <div className="kpi">
          <div className="kpi-top"><span className="kpi-label">Онбординг</span></div>
          <div className="kpi-val">{checklist ? checklist.completed + '/' + checklist.total : '—'}</div>
          <div className="kpi-foot"><span>шагов пройдено</span></div>
        </div>
        <div className="kpi">
          <div className="kpi-top"><span className="kpi-label">Почта</span></div>
          <div className="kpi-val" style={{ fontSize: 15, wordBreak: 'break-all' }}>{me?.email ?? '—'}</div>
          <div className="kpi-foot"><span>учётная запись</span></div>
        </div>
      </div>

      <div className="grid g-2-1 mt-16" style={{ alignItems: 'start' }}>
        <div className="card card-flush">
          <div className="card-hd">
            <h2 className="t-h3">Опросы для меня</h2>
            <div className="spacer" />
            <a className="btn btn-sm btn-ghost" href="#/surveys">Все опросы →</a>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Опрос</th><th>Статус</th><th></th></tr></thead>
              <tbody>
                {pendingSurveys.length === 0 && (
                  <tr><td colSpan={3} className="muted" style={{ padding: 20 }}>Активных опросов нет</td></tr>
                )}
                {pendingSurveys.map((survey) => (
                  <tr key={survey.id}>
                    <td><span className="t-main">{survey.title}</span></td>
                    <td><span className="badge badge-warn">не пройден</span></td>
                    <td className="t-actions">
                      {/*
                        «Пройти» открывает сам опрос, а не общий список:
                        исследование передаётся странице опросов намерением.
                        Опрос без вопросов проходить нечего — вместо кнопки
                        честная подпись, иначе человек попадал в пустое окно.
                      */}
                      {survey.questionCount === 0 ? (
                        <span className="t-xs muted" title="В опросе нет ни одного вопроса">
                          Нет вопросов
                        </span>
                      ) : (
                        <a
                          className="btn btn-sm btn-primary"
                          href="#/surveys"
                          onClick={() => rememberSurveyIntent(survey.id)}
                        >
                          Пройти
                        </a>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="grid" style={{ gap: 14 }}>
          <div className="card card-flush">
            <div className="card-hd"><h2 className="t-h3">Онбординг</h2></div>
            <div className="card-bd">
              {checklist ? (
                <>
                  <div className="row" style={{ justifyContent: 'space-between' }}>
                    <span className="t-sm">пройдено</span>
                    <strong>{checklist.completed} из {checklist.total}</strong>
                  </div>
                  <div style={{ height: 6, borderRadius: 4, background: 'var(--surface-inset)', overflow: 'hidden', marginTop: 6 }}>
                    <div style={{ width: checklist.percent + '%', height: '100%', background: 'var(--ok)' }} />
                  </div>
                </>
              ) : <span className="t-sm muted">нет данных</span>}
              <a className="btn btn-sm btn-outline mt-8" href="#/onboarding">Портал →</a>
            </div>
          </div>

          <div className="card card-flush">
            <div className="card-hd"><h2 className="t-h3">Записки</h2></div>
            <div className="card-bd">
              <div className="kv">
                <span className="k">В работе</span>
                <span className="v num">{memosInWork.length}</span>
              </div>
              <div className="t-xs muted mt-8">
                Ждут решения руководителя или HR. История — в «Моём пути».
              </div>
              <a className="btn btn-sm btn-outline mt-8" href="#/memos">Открыть раздел →</a>
            </div>
          </div>
        </div>
      </div>
    </Shell>
  );
}
