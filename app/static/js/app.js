document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy]");
  if (!button) return;

  const input = document.querySelector(button.dataset.copy);
  if (!input) return;

  try {
    await navigator.clipboard.writeText(input.value);
    const original = button.textContent;
    button.textContent = "Copiado";
    setTimeout(() => {
      button.textContent = original;
    }, 1400);
  } catch {
    input.select();
    document.execCommand("copy");
  }
});

document.addEventListener("click", (event) => {
  const toggle = event.target.closest("[data-toggle-target]");
  if (!toggle) return;

  const target = document.querySelector(toggle.dataset.toggleTarget);
  if (!target) return;

  target.hidden = !target.hidden;
});

const closeDeactivateModal = () => {
  const modal = document.querySelector("[data-deactivate-modal]");
  if (!modal) return;

  const form = modal.querySelector("[data-deactivate-form]");
  const label = modal.querySelector("[data-deactivate-label]");
  const textarea = modal.querySelector("textarea[name='motivo']");
  modal.hidden = true;
  if (form) form.removeAttribute("action");
  if (label) label.textContent = "";
  if (textarea) textarea.value = "";
};

document.addEventListener("DOMContentLoaded", closeDeactivateModal);

document.addEventListener("click", (event) => {
  const opener = event.target.closest("[data-open-deactivate]");
  const modal = document.querySelector("[data-deactivate-modal]");
  if (opener && modal) {
    event.preventDefault();
    const form = modal.querySelector("[data-deactivate-form]");
    const label = modal.querySelector("[data-deactivate-label]");
    const textarea = modal.querySelector("textarea[name='motivo']");
    if (!form || !label || !textarea || !opener.dataset.vehicleId) return;

    form.action = `/vehiculos/${opener.dataset.vehicleId}/baja`;
    label.textContent = opener.dataset.vehicleLabel;
    textarea.value = "";
    modal.hidden = false;
    textarea.focus();
    return;
  }

  const closer = event.target.closest("[data-close-modal]");
  if (closer && modal) {
    event.preventDefault();
    closeDeactivateModal();
  }

  if (event.target === modal) {
    closeDeactivateModal();
  }
});

document.addEventListener("submit", (event) => {
  const form = event.target.closest("[data-deactivate-form]");
  if (!form) return;

  if (!form.action.includes("/vehiculos/") || !form.action.endsWith("/baja")) {
    event.preventDefault();
    closeDeactivateModal();
  }
});

document.addEventListener("click", (event) => {
  const row = event.target.closest(".clickable-row[data-href]");
  if (!row) return;
  if (event.target.closest("a, button, input, select, textarea, form, label")) return;
  window.location.href = row.dataset.href;
});

document.querySelectorAll("[data-date-range-form]").forEach((form) => {
  const start = form.querySelector("[data-start-date]");
  const end = form.querySelector("[data-end-date]");
  const error = form.querySelector("[data-date-error]");
  if (!start || !end) return;

  const syncDateBounds = () => {
    end.min = start.value || end.min;
    if (end.value && start.value && end.value < start.value) {
      end.setCustomValidity("La fecha de regreso no puede ser anterior a la fecha de salida.");
      if (error) error.hidden = false;
    } else {
      end.setCustomValidity("");
      if (error) error.hidden = true;
    }
  };

  start.addEventListener("change", syncDateBounds);
  end.addEventListener("change", syncDateBounds);
  form.addEventListener("submit", syncDateBounds);
  syncDateBounds();
});
