(function () {
    if (window.customElements && !window.customElements.get('contact-card-form')) {
      class ContactCardForm extends HTMLElement {
        connectedCallback() {
          const form = this.querySelector('form');
          if (!form) return;
  
          form.addEventListener('submit', (event) => {
            event.preventDefault();
  
            // Custom JS validation for fields with more complex rules
            const phoneField = form.querySelector('[data-wwai-field="phone"]');
            const emailField = form.querySelector('[data-wwai-field="email"]');
            const zipField = form.querySelector('[data-wwai-field="zip"]');
  
            if (phoneField) {
              phoneField.setCustomValidity('');
            }
            if (emailField) {
              emailField.setCustomValidity('');
            }
            if (zipField) {
              zipField.setCustomValidity('');
            }
  
            const phoneRegex = /^[+0-9 ()-]{7,20}$/; // 7–20 chars: digits, space, +, (), -
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            const zipRegex = /^[0-9]{3,10}$/; // 3–10 digits
  
            if (phoneField && phoneField.value && !phoneRegex.test(phoneField.value)) {
              phoneField.setCustomValidity(
                'Please enter a valid phone number (7–20 digits; +, spaces, brackets, and dashes allowed).'
              );
              phoneField.reportValidity();
              return;
            }
  
            if (emailField && emailField.value && !emailRegex.test(emailField.value)) {
              emailField.setCustomValidity('Please enter a valid email address (e.g. name@example.com).');
              emailField.reportValidity();
              return;
            }
  
            if (zipField && zipField.value && !zipRegex.test(zipField.value)) {
              zipField.setCustomValidity('Please enter a valid ZIP/postal code (3–10 digits).');
              zipField.reportValidity();
              return;
            }
  
            // Native HTML5 validation for required/minlength/etc.
            if (!form.checkValidity()) {
              form.reportValidity();
              return;
            }
  
            const payload = {};
  
            // Capture form-level metadata
            const formType = form.getAttribute('data-wwai-form-type');
            if (formType) {
              payload.form_type = formType;
            }
  
            Array.from(form.elements).forEach((el) => {
              if (!el.name) return;
              if (el.type === 'submit') return;
  
              const key = el.dataset.wwaiField || el.name;
              let value;
  
              if (el.type === 'checkbox') {
                value = el.checked;
              } else {
                value = el.value;
              }
  
              payload[key] = value;
            });
  
            console.log('Contact form JSON payload:', payload);
          });
        }
      }
  
      window.customElements.define('contact-card-form', ContactCardForm);
    }
  })();  