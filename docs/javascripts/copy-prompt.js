// "Copy prompt" button in the Build with AI card on the home page.
document$.subscribe(function () {
  document.querySelectorAll(".build-with-ai .copy-prompt").forEach(function (btn) {
    if (btn.dataset.bound) return;
    btn.dataset.bound = "1";
    btn.addEventListener("click", function () {
      var code = btn.closest(".build-with-ai").querySelector("pre code");
      if (!code) return;
      navigator.clipboard.writeText(code.innerText.trim()).then(function () {
        btn.textContent = "Copied!";
        setTimeout(function () { btn.textContent = "Copy prompt"; }, 1500);
      });
    });
  });
});
