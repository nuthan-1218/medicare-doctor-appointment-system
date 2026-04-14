/* script.js — MediCare Client-Side JavaScript */

document.addEventListener('DOMContentLoaded', function () {

  // ══════════════════════════════════════════════════════════════
  // 1. REGISTRATION FORM VALIDATION
  // ══════════════════════════════════════════════════════════════
  const registerForm = document.getElementById('registerForm');
  if (registerForm) {
    registerForm.addEventListener('submit', function (e) {
      const name     = document.getElementById('name');
      const email    = document.getElementById('email');
      const phone    = document.getElementById('phone');
      const password = document.getElementById('password');
      let valid = true;

      clearErrors();

      if (!name.value.trim() || name.value.trim().length < 2) {
        showError(name, 'Name must be at least 2 characters.');
        valid = false;
      }

      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailRegex.test(email.value.trim())) {
        showError(email, 'Please enter a valid email address.');
        valid = false;
      }

      if (!/^\d{10}$/.test(phone.value.trim())) {
        showError(phone, 'Phone number must be exactly 10 digits.');
        valid = false;
      }

      if (password.value.length < 6) {
        showError(password, 'Password must be at least 6 characters.');
        valid = false;
      }

      if (!valid) e.preventDefault();
    });
  }

  // ══════════════════════════════════════════════════════════════
  // 2. BOOKING FORM — Enforce min date + time slot required
  // ══════════════════════════════════════════════════════════════
  const bookForm = document.getElementById('bookingForm');
  if (bookForm) {
    const dateInput = document.getElementById('appointment_date');
    if (dateInput) {
      // Set minimum to today
      const today = new Date().toISOString().split('T')[0];
      dateInput.setAttribute('min', today);
    }

    bookForm.addEventListener('submit', function (e) {
      clearErrors();
      let valid = true;

      const dateField = document.getElementById('appointment_date');
      const slotField = document.getElementById('time_slot');

      if (!dateField.value) {
        showError(dateField, 'Please select an appointment date.');
        valid = false;
      } else {
        const selected = new Date(dateField.value);
        const today    = new Date();
        today.setHours(0, 0, 0, 0);
        if (selected < today) {
          showError(dateField, 'Date cannot be in the past.');
          valid = false;
        }
      }

      if (!slotField.value) {
        showError(slotField, 'Please select a time slot.');
        valid = false;
      }

      if (!valid) e.preventDefault();
    });
  }

  // ══════════════════════════════════════════════════════════════
  // 3. ADD DOCTOR FORM VALIDATION
  // ══════════════════════════════════════════════════════════════
  const addDoctorForm = document.getElementById('addDoctorForm');
  if (addDoctorForm) {
    addDoctorForm.addEventListener('submit', function (e) {
      clearErrors();
      let valid = true;

      const name = document.getElementById('name');
      const spec = document.getElementById('specialization');
      const exp  = document.getElementById('experience');

      if (!name.value.trim() || name.value.trim().length < 2) {
        showError(name, 'Doctor name must be at least 2 characters.');
        valid = false;
      }
      if (!spec.value.trim()) {
        showError(spec, 'Specialization is required.');
        valid = false;
      }
      if (!exp.value || isNaN(exp.value) || parseInt(exp.value) < 0) {
        showError(exp, 'Enter a valid number of years (0 or more).');
        valid = false;
      }

      if (!valid) e.preventDefault();
    });
  }

  // ══════════════════════════════════════════════════════════════
  // 4. CONFIRM DIALOGS — Approve / Reject / Toggle / Reject-All
  // ══════════════════════════════════════════════════════════════
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      const msg = el.getAttribute('data-confirm');
      if (!confirm(msg)) {
        e.preventDefault();
        e.stopImmediatePropagation();
      }
    });
  });

  // ══════════════════════════════════════════════════════════════
  // 5. AUTO-DISMISS FLASH MESSAGES after 5 seconds
  // ══════════════════════════════════════════════════════════════
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    }, 5000);
  });

  // ══════════════════════════════════════════════════════════════
  // 6. NAVBAR — highlight active link
  // ══════════════════════════════════════════════════════════════
  const currentPath = window.location.pathname;
  document.querySelectorAll('.nav-link').forEach(function (link) {
    if (link.getAttribute('href') === currentPath) {
      link.classList.add('active');
      link.style.background = 'rgba(255,255,255,0.18)';
    }
  });


  // ══════════════════════════════════════════════════════════════
  // HELPERS
  // ══════════════════════════════════════════════════════════════
  function showError(input, message) {
    input.classList.add('is-invalid');
    const feedback = document.createElement('div');
    feedback.className = 'invalid-feedback';
    feedback.textContent = message;
    input.parentNode.appendChild(feedback);
  }

  function clearErrors() {
    document.querySelectorAll('.is-invalid').forEach(function (el) {
      el.classList.remove('is-invalid');
    });
    document.querySelectorAll('.invalid-feedback').forEach(function (el) {
      el.remove();
    });
  }

});
