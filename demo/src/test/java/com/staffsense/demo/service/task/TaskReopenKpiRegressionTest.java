package com.staffsense.demo.service.task;

import com.staffsense.demo.model.GradeLevel;
import com.staffsense.demo.model.KpiRecord;
import com.staffsense.demo.model.Project;
import com.staffsense.demo.model.Role;
import com.staffsense.demo.model.Task;
import com.staffsense.demo.model.TaskStatus;
import com.staffsense.demo.model.User;
import com.staffsense.demo.repository.ProjectRepository;
import com.staffsense.demo.repository.TaskRepository;
import com.staffsense.demo.repository.UserRepository;
import com.staffsense.demo.repository.kpi.KpiRecordRepository;
import com.staffsense.demo.repository.workload.WorkloadRecordRepository;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Регрессия BR-009: смена статуса задачи не должна падать из-за KPI.
 *
 * <p>Воспроизводит симптом: задача переоткрыта дважды
 * ({@code reopenedCount = 2}) и является единственной завершённой задачей
 * сотрудника за текущий месяц. Старая формула считала
 * {@code reopenRate = сумма reopenedCount / число завершённых задач = 2 / 1 = 2},
 * что нарушало {@code @Max(1)} на {@link KpiRecord#getReopenRate()} и CHECK
 * {@code kpi_records_reopen_rate_check} (0..1). Исключение возникало внутри
 * {@code @Transactional} пересчёта KPI, транзакция помечалась rollback-only,
 * и {@code POST /api/tasks/{id}/status} отвечал 500 — хотя изменение самой
 * задачи к KPI отношения не имеет.
 *
 * <p>Тест ходит через HTTP-ручку (а не только через сервис), потому что
 * симптом проявлялся именно на коммите транзакции: локальный catch в
 * {@code TaskService.recalculateMetrics} ошибку не отменял.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class TaskReopenKpiRegressionTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private TaskRepository taskRepository;

    @Autowired
    private ProjectRepository projectRepository;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private KpiRecordRepository kpiRecordRepository;

    @Autowired
    private WorkloadRecordRepository workloadRecordRepository;

    private User assignee;
    private Task task;

    @AfterEach
    void cleanUp() {
        // Контекст Spring (и H2) общий на весь прогон: за собой убираем.
        if (task != null && task.getId() != null) {
            taskRepository.findById(task.getId()).ifPresent(taskRepository::delete);
        }
        if (assignee != null && assignee.getId() != null) {
            kpiRecordRepository.findByUserIdOrderByPeriodEndDesc(assignee.getId())
                    .forEach(kpiRecordRepository::delete);
            workloadRecordRepository.findByUserIdOrderByPeriodEndDesc(assignee.getId())
                    .forEach(workloadRecordRepository::delete);
            userRepository.findById(assignee.getId()).ifPresent(userRepository::delete);
        }
    }

    @Test
    @DisplayName("Задача, переоткрытая дважды, переводится в DONE без 500; reopenRate остаётся в [0,1]")
    void twiceReopenedTaskCanBeCompleted() throws Exception {
        User admin = userRepository.findAll().stream()
                .filter(u -> u.getRole() == Role.ADMIN)
                .findFirst().orElseThrow();
        Project project = projectRepository.findAll().stream().findFirst().orElseThrow();

        assignee = userRepository.save(User.builder()
                .fullName("Регрессия KPI: исполнитель")
                .email("kpi.reopen." + UUID.randomUUID() + "@test.local")
                .passwordHash("hash")
                .role(Role.EMPLOYEE)
                .department("Engineering")
                .position("Developer")
                .salary(new BigDecimal("100000"))
                .gradeLevel(GradeLevel.MIDDLE)
                .weeklyCapacityHours(40)
                .hireDate(LocalDate.now().minusYears(1))
                .active(true)
                .build());

        task = taskRepository.save(Task.builder()
                .project(project)
                .assignee(assignee)
                .title("Регрессия BR-009: задача переоткрыта дважды")
                .status(TaskStatus.REVIEW)
                .reopenedCount(2)
                .estimateHours(8.0)
                .dueDate(LocalDate.now().plusDays(3))
                .build());

        // REVIEW → DONE: до исправления здесь был 500 (reopenRate = 2/1).
        changeStatus(admin, TaskStatus.DONE);

        Task done = taskRepository.findById(task.getId()).orElseThrow();
        assertEquals(TaskStatus.DONE, done.getStatus(), "статус задачи сохранён");
        assertNotNull(done.getCompletedAt(), "дата завершения проставлена (BR-014)");
        assertEquals(2, done.getReopenedCount(), "счётчик переоткрытий не сброшен");

        KpiRecord kpi = currentMonthKpi();
        assertNotNull(kpi, "KPI за текущий месяц пересчитан при смене статуса");
        assertEquals(1.0, kpi.getReopenRate(), 1e-9,
                "одна завершённая задача, переоткрытая дважды, даёт долю 1.0, а не 2.0");
        assertTrue(kpi.getReopenRate() >= 0.0 && kpi.getReopenRate() <= 1.0,
                "reopenRate — доля 0..1, получено " + kpi.getReopenRate());
        assertNotNull(kpi.getKpiScore(), "KPI-балл рассчитан");
        assertTrue(kpi.getKpiScore() >= 0.0 && kpi.getKpiScore() <= 100.0,
                "KPI-балл в диапазоне 0..100, получено " + kpi.getKpiScore());
        assertEquals(LocalDate.now().withDayOfMonth(1), kpi.getPeriodStart(),
                "пересчитан период текущего месяца");

        // Ещё один цикл переоткрытия: событий уже 3, но доля задач остаётся ≤ 1.
        changeStatus(admin, TaskStatus.IN_PROGRESS);
        changeStatus(admin, TaskStatus.REVIEW);
        changeStatus(admin, TaskStatus.DONE);

        Task doneAgain = taskRepository.findById(task.getId()).orElseThrow();
        assertEquals(TaskStatus.DONE, doneAgain.getStatus());
        assertEquals(3, doneAgain.getReopenedCount(), "переоткрытие учтено (BR-014)");

        KpiRecord recalculated = currentMonthKpi();
        assertNotNull(recalculated, "KPI пересчитан повторно");
        assertEquals(1.0, recalculated.getReopenRate(), 1e-9,
                "три события переоткрытия одной задачи не увеличивают долю больше единицы");
        assertEquals(1, kpiRecordRepository
                        .findByUserIdOrderByPeriodEndDesc(assignee.getId()).size(),
                "пересчёт обновляет запись периода (upsert), а не плодит дубликаты");
        assertTrue(recalculated.getKpiScore() >= 0.0 && recalculated.getKpiScore() <= 100.0);
    }

    /** POST /api/tasks/{id}/status от имени ADMIN; проверяет 200 и сохранённый статус. */
    private void changeStatus(User admin, TaskStatus target) throws Exception {
        mockMvc.perform(post("/api/tasks/{id}/status", task.getId())
                        .with(csrf())
                        .with(user(admin.getEmail())
                                .authorities(new SimpleGrantedAuthority("ROLE_ADMIN")))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"status\":\"" + target.name() + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value(target.name()));
    }

    private KpiRecord currentMonthKpi() {
        LocalDate today = LocalDate.now();
        return kpiRecordRepository
                .findFirstByUserIdAndPeriodStartAndPeriodEnd(assignee.getId(),
                        today.withDayOfMonth(1), today.withDayOfMonth(today.lengthOfMonth()))
                .orElse(null);
    }
}
