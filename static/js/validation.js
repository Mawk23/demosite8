// Basic client-side validation for register/edit forms
document.addEventListener('DOMContentLoaded', function () {
  function validateForm(e) {
    const form = e.target;
    const username = form.querySelector('[name="username"]').value.trim();
    const email = form.querySelector('[name="email"]').value.trim();
    const bio = form.querySelector('[name="bio"]').value || '';

    const unameRegex = /^[A-Za-z0-9_\-]{3,30}$/;
    if (!unameRegex.test(username)) {
      alert('Username must be 3-30 characters and only letters, numbers, - or _.');
      e.preventDefault();
      return false;
    }

    const emailRegex = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
    if (!emailRegex.test(email)) {
      alert('Please enter a valid email address.');
      e.preventDefault();
      return false;
    }

    if (bio.length > 1000) {
      alert('Bio must be 1000 characters or fewer.');
      e.preventDefault();
      return false;
    }

    return true;
  }

  const registerForm = document.querySelector('form[method="post"]');
  if (registerForm) {
    registerForm.addEventListener('submit', validateForm);
  }
});
