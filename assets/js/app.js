const TaskHub = {
  debounce(fn, delay = 300) {
    let timer = null;
    return function (...args) {
      clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), delay);
    };
  },

  showToast(message, type = 'info') {
    const container = $('#toast-container');
    if (!container.length) return;

    const bgClass = type === 'error' ? 'bg-danger text-white'
      : type === 'success' ? 'bg-success text-white'
      : 'bg-dark text-white';

    const toastEl = $('<div class="toast align-items-center border-0" role="alert" aria-live="assertive" aria-atomic="true"></div>')
      .addClass(bgClass);
    const flexDiv = $('<div class="d-flex"></div>');
    const bodyDiv = $('<div class="toast-body"></div>').text(message);
    const closeBtn = $('<button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>');

    flexDiv.append(bodyDiv, closeBtn);
    toastEl.append(flexDiv);
    container.append(toastEl);

    const toast = new bootstrap.Toast(toastEl[0], { delay: 2500 });
    toast.show();
    toastEl.on('hidden.bs.toast', function () {
      $(this).remove();
    });
  },

  confirmDelete(message, onConfirm) {
    let modalEl = $('#taskhub-confirm-modal');
    if (!modalEl.length) {
      modalEl = $(`
        <div class="modal fade" id="taskhub-confirm-modal" tabindex="-1" aria-hidden="true">
          <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content">
              <div class="modal-header">
                <h5 class="modal-title">Confirm Delete</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
              </div>
              <div class="modal-body" id="taskhub-confirm-msg"></div>
              <div class="modal-footer">
                <button type="button" class="btn btn-secondary btn-sm" data-bs-dismiss="modal">Cancel</button>
                <button type="button" class="btn btn-danger btn-sm" id="taskhub-confirm-yes">Delete</button>
              </div>
            </div>
          </div>
        </div>
      `);
      $('body').append(modalEl);
    }

    $('#taskhub-confirm-msg').text(message || 'Are you sure you want to delete this item?');
    const modal = new bootstrap.Modal(modalEl[0]);

    $('#taskhub-confirm-yes').off('click').on('click', function () {
      modal.hide();
      if (typeof onConfirm === 'function') {
        onConfirm();
      }
    });

    modal.show();
  }
};

$(function () {
  // 1. Live task status update via AJAX
  $(document).on('change', '.task-status-select', function () {
    const select = $(this);
    const taskId = select.data('task-id');
    const newStatus = select.val();
    const prevStatus = select.data('prev-status') || select.find('option:not(:selected)').first().val();

    if (!select.data('prev-status')) {
      select.data('prev-status', prevStatus);
    }

    $.ajax({
      url: '/project-task-hub/task_status.php',
      method: 'POST',
      dataType: 'json',
      data: { task_id: taskId, status: newStatus, csrf_token: $('meta[name="csrf-token"]').attr('content') },
      success: function (res) {
        if (res && res.ok) {
          select.data('prev-status', newStatus);
          const row = select.closest('tr');
          if (newStatus === 'completed') {
            row.removeClass('task-overdue');
          }
          TaskHub.showToast('Task status updated.', 'success');
        } else {
          select.val(select.data('prev-status'));
          TaskHub.showToast((res && res.message) || 'Failed to update status.', 'error');
        }
      },
      error: function () {
        select.val(select.data('prev-status'));
        TaskHub.showToast('Network error while updating status.', 'error');
      }
    });
  });

  // Track initial status on focus
  $(document).on('focus', '.task-status-select', function () {
    $(this).data('prev-status', $(this).val());
  });

  // 2. Live search & filtering via search_tasks.php
  const projectContainer = $('#project-view');
  if (projectContainer.length) {
    const projectId = projectContainer.data('project-id');

    const runSearch = TaskHub.debounce(function () {
      const q = $('#task-search').val() || '';
      const status = $('#task-status-filter').val() || '';
      const priority = $('#task-priority-filter').val() || '';

      $.getJSON('/project-task-hub/search_tasks.php', {
        project_id: projectId,
        q: q,
        status: status,
        priority: priority
      }, function (res) {
        const tbody = $('#tasks-tbody');
        tbody.empty();

        const tasks = (res && Array.isArray(res.tasks)) ? res.tasks : [];
        if (tasks.length === 0) {
          const emptyRow = $('<tr></tr>');
          const emptyCell = $('<td colspan="6" class="text-center text-muted py-4"></td>').text('No matching tasks found.');
          emptyRow.append(emptyCell);
          tbody.append(emptyRow);
          return;
        }

        tasks.forEach(function (task) {
          const tr = $('<tr></tr>').attr('data-task-id', task.id);
          if (task.is_overdue) {
            tr.addClass('task-overdue');
          }

          const titleTd = $('<td class="fw-semibold"></td>').text(task.title || '');
          const assigneeTd = $('<td></td>').text(task.assignee_name || 'Unassigned');

          const prio = task.priority || 'medium';
          const prioClass = prio === 'high' ? 'bg-danger' : (prio === 'low' ? 'bg-secondary' : 'bg-info text-dark');
          const badge = $('<span class="badge"></span>').addClass(prioClass).text(prio);
          const prioTd = $('<td></td>').append(badge);

          const dueTd = $('<td></td>').text(task.due_date || '-');

          const select = $('<select class="form-select form-select-sm task-status-select"></select>')
            .attr('data-task-id', task.id);

          ['pending', 'in_progress', 'completed'].forEach(function (st) {
            const opt = $('<option></option>').val(st).text(st);
            if (task.status === st) {
              opt.prop('selected', true);
            }
            select.append(opt);
          });
          select.data('prev-status', task.status);

          const statusTd = $('<td></td>').append(select);

          const editLink = $('<a class="btn btn-sm btn-outline-secondary"></a>')
            .attr('href', '/project-task-hub/task_form.php?id=' + encodeURIComponent(task.id) + '&project_id=' + encodeURIComponent(projectId))
            .text('Edit');
          const actionsTd = $('<td></td>').append(editLink);

          tr.append(titleTd, assigneeTd, prioTd, dueTd, statusTd, actionsTd);
          tbody.append(tr);
        });
      });
    }, 250);

    $('#task-search').on('input', runSearch);
    $('#task-status-filter, #task-priority-filter').on('change', runSearch);
  }

  // 3. Dashboard stats refresh via dashboard_stats.php
  $('#refresh-stats-btn').on('click', function () {
    $.getJSON('/project-task-hub/dashboard_stats.php', function (res) {
      if (res) {
        $('#stat-pending').text(res.pending ?? 0);
        $('#stat-in-progress').text(res.in_progress ?? 0);
        $('#stat-completed').text(res.completed ?? 0);
        $('#stat-overdue').text(res.overdue ?? 0);
      }
    });
  });

  // 4. Delete confirmation using Bootstrap modal
  $(document).on('click', '.btn-delete-confirm', function (e) {
    const trigger = $(this);
    const form = trigger.closest('form');
    const msg = trigger.data('confirm-message') || 'Are you sure you want to delete this item?';

    if (form.length) {
      e.preventDefault();
      TaskHub.confirmDelete(msg, function () {
        form.off('submit').submit();
      });
    }
  });

  // 5. Basic form validation with clear error messages
  $('form[data-validate="true"]').on('submit', function (e) {
    const form = $(this);
    form.find('.validation-error-msg').remove();
    let valid = true;

    form.find('[required]').each(function () {
      const field = $(this);
      const val = (field.val() || '').trim();
      if (!val) {
        valid = false;
        field.addClass('is-invalid');
        const err = $('<div class="text-danger small mt-1 validation-error-msg"></div>')
          .text('This field is required.');
        field.after(err);
      } else {
        field.removeClass('is-invalid');
      }
    });

    if (!valid) {
      e.preventDefault();
    }
  });
});