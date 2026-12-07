(function () {
  "use strict";

  function getCookie(name) {
    var match = document.cookie.match(new RegExp("(^|;\\s*)" + name + "=([^;]*)"));
    return match ? decodeURIComponent(match[2]) : "";
  }

  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest(".itam-secret-btn");
    if (!button) return;
    event.preventDefault();

    var widget = button.closest(".itam-secret-widget");
    var output = widget ? widget.querySelector(".itam-secret-value") : null;
    if (!output) return;

    var action = button.getAttribute("data-action");
    var url = button.getAttribute("data-url");
    output.textContent = "Загрузка…";

    fetch(url, {
      method: "POST",
      headers: { "X-CSRFToken": getCookie("csrftoken"), "Accept": "application/json" },
      credentials: "same-origin",
    })
      .then(function (response) {
        return response.json().then(function (data) { return { ok: response.ok, data: data }; });
      })
      .then(function (result) {
        if (!result.ok) {
          output.textContent = result.data.error || "Ошибка доступа";
          return;
        }
        if (action === "copy") {
          var copied = false;
          if (navigator.clipboard && window.isSecureContext) {
            navigator.clipboard.writeText(result.data.secret).then(function () {}, function () {});
            copied = true;
          } else {
            copied = fallbackCopy(result.data.secret);
          }
          output.textContent = copied ? "Скопировано в буфер" : "Не удалось скопировать";
          setTimeout(function () { output.textContent = ""; }, 15000);
        } else {
          output.textContent = result.data.secret;
          setTimeout(function () { output.textContent = ""; }, 30000);
        }
      })
      .catch(function () { output.textContent = "Ошибка сети"; });
  });
})();
