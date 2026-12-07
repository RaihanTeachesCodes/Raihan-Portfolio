/* Admin page behaviour: visual editors, image uploads inside posts, delete confirmation, unsaved-changes warning. */
(function () {
  "use strict";
  var csrf = document.querySelector('meta[name="csrf-token"]').content;

  function uploadImage(quill) {
    var input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.onchange = function () {
      var file = input.files[0];
      if (!file) return;
      var data = new FormData();
      data.append("image", file);
      var range = quill.getSelection(true);
      quill.insertText(range.index, "Uploading image…", { italic: true });
      fetch("/admin/upload", { method: "POST", body: data, headers: { "X-CSRF-Token": csrf }, credentials: "same-origin" })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, body: j }; }); })
        .then(function (res) {
          quill.deleteText(range.index, "Uploading image…".length);
          if (!res.ok) throw new Error(res.body.error || "Upload failed");
          quill.insertEmbed(range.index, "image", res.body.url, "user");
          quill.setSelection(range.index + 1);
        })
        .catch(function (err) {
          alert("Could not upload the image: " + err.message);
        });
    };
    input.click();
  }

  var editors = [];
  document.querySelectorAll(".editor").forEach(function (el) {
    var form = el.closest("form");
    var hidden = form.querySelector('input[type=hidden][name="' + el.dataset.for + '"]');
    var quill = new Quill(el, {
      theme: "snow",
      placeholder: "Start writing…",
      modules: {
        toolbar: {
          container: [
            [{ header: [2, 3, false] }],
            ["bold", "italic", "underline", "strike"],
            [{ list: "ordered" }, { list: "bullet" }],
            ["blockquote", "code-block", "link", "image"],
            ["clean"]
          ],
          handlers: { image: function () { uploadImage(quill); } }
        }
      }
    });
    if (hidden.value) quill.clipboard.dangerouslyPasteHTML(hidden.value);  // stored HTML is already sanitised
    quill.history.clear();
    editors.push({ quill: quill, hidden: hidden });
  });

  var dirty = false;
  document.querySelectorAll("form.form").forEach(function (form) {
    form.addEventListener("input", function () { dirty = true; });
    form.addEventListener("change", function () { dirty = true; });
    form.addEventListener("submit", function () {
      editors.forEach(function (e) {
        if (form.contains(e.hidden)) e.hidden.value = e.quill.getLength() > 1 ? e.quill.getSemanticHTML() : "";
      });
      dirty = false;
    });
  });
  editors.forEach(function (e) { e.quill.on("text-change", function (d, o, source) { if (source === "user") dirty = true; }); });
  window.addEventListener("beforeunload", function (ev) {
    if (dirty) { ev.preventDefault(); ev.returnValue = ""; }
  });

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (ev) {
      if (!confirm(form.dataset.confirm)) ev.preventDefault();
      else dirty = false;
    });
  });
})();
