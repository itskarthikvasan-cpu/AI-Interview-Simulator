const uploadBtn = document.getElementById('uploadBtn');
const resumeInput = document.getElementById('resumeInput');

uploadBtn.addEventListener('click', () => {
  resumeInput.click();
});

resumeInput.addEventListener('change', () => {
  if (resumeInput.files.length > 0) {
    alert(`Selected file: ${resumeInput.files[0].name}`);
  }
});
