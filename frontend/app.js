/* React source, written without JSX so no native build tool is needed. */
"use strict";
const h = React.createElement;
const icons = {
  image: "M3 3h18v18H3z M3 17l6-6 5 5 3-3 4 4 M16 7h.1",
  video: "M3 5h18v14H3z M10 8l6 4-6 4z",
  sheet: "M4 3h16v18H4z M4 9h16 M4 15h16 M10 3v18",
  person: "M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8 M4 21v-2a8 8 0 0 1 16 0v2",
  home: "M3 10 12 3l9 7v10H3z M9 20v-7h6v7",
  drive: "M4 5h16l2 10v4H2v-4z M2 15h20 M17 17h2",
  folder: "M3 5h7l2 3h9v12H3z",
  share:
    "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M5 21v-3a7 7 0 0 1 14 0v3 M19 8h4 M21 6v4",
  trash: "M4 7h16 M9 7V4h6v3 M6 7l1 14h10l1-14 M10 10v7 M14 10v7",
  search: "M16 16l5 5 M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0",
  settings:
    "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8 M10 2h4l1 3 3 1 3 1v4l-2 2v3l1 3-3 2-3-1-2 2h-3l-2-3-3-1-2-1v-4l3-2V8L4 5l3-2z",
  bell: "M5 17h14l-2-4V9a5 5 0 0 0-10 0v4z M10 20h4",
  upload: "M12 16V3 M7 8l5-5 5 5 M4 15v6h16v-6",
  new: "M3 5h7l2 3h9v12H3z M12 10v7 M9 13.5h6",
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  list: "M8 5h13 M8 12h13 M8 19h13 M3 5h1 M3 12h1 M3 19h1",
  dots: "M4 12h.1 M12 12h.1 M20 12h.1",
  chevron: "M9 18l6-6-6-6",
  close: "M5 5l14 14 M19 5 5 19",
  logout: "M10 3H4v18h6 M10 12h11 M17 8l4 4-4 4",
  file: "M5 3h9l5 5v13H5z M14 3v6h5 M8 13h8 M8 17h6",
  download: "M12 3v13 M7 11l5 5 5-5 M4 17v4h16v-4",
  star: "M12 2l3 7 8 1-6 5 2 8-7-4-7 4 2-8-6-5 8-1z",
  check: "M4 12l5 5L20 6",
  users:
    "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M2 21v-3a7 7 0 0 1 14 0v3 M17 4a4 4 0 0 1 0 8 M22 21v-3a6 6 0 0 0-4-5",
  activity: "M2 12h4l3-8 5 16 3-8h5",
  lock: "M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3",
  eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7 M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
  menu: "M3 5h18 M3 12h18 M3 19h18",
  clock: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18 M12 6v6l4 2",
};
function I(name, size = 17) {
  return h(
    "svg",
    {
      width: size,
      height: size,
      viewBox: "0 0 24 24",
      fill: "none",
      stroke: "currentColor",
      strokeWidth: name === "dots" ? 3 : 1.65,
      strokeLinecap: "round",
      strokeLinejoin: "round",
      "aria-hidden": true,
    },
    h("path", { d: icons[name] || icons.file }),
  );
}
function btn(label, onClick, kind = "", icon = null, extra = {}) {
  return h(
    "button",
    { type: "button", className: "btn " + kind, onClick, ...extra },
    icon && I(icon),
    label,
  );
}
function iconbtn(name, label, fn, extra = {}) {
  return h(
    "button",
    {
      type: "button",
      className: "icon-btn",
      title: label,
      "aria-label": label,
      onClick: fn,
      ...extra,
    },
    I(name),
  );
}
function bytes(n) {
  if (!n) return "0 B";
  const i = Math.min(4, Math.floor(Math.log(n) / Math.log(1024)));
  return (
    (n / 1024 ** i).toLocaleString(undefined, {
      maximumFractionDigits: i ? 1 : 0,
    }) +
    " " +
    ["B", "KB", "MB", "GB", "TB"][i]
  );
}
function date(s) {
  return new Date(s).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}
function kind(r) {
  if (r.kind === "folder") return ["folder", "Folder"];
  if (r.mime.startsWith("image/")) return ["image", "Image"];
  if (r.mime.startsWith("video/") || r.mime.startsWith("audio/"))
    return ["media", "Media"];
  if (/pdf/.test(r.mime)) return ["pdf", "PDF"];
  if (/sheet|excel|csv/.test(r.mime) || /\.xlsx?$/i.test(r.name))
    return ["sheet", "Spreadsheet"];
  if (/zip|compressed|rar/.test(r.mime)) return ["zip", "Archive"];
  return ["doc", "Document"];
}
function isOfficeDocument(r) {
  return /\.(doc|docx|xls|xlsx|ppt|pptx)$/i.test(r.name);
}
function FileIcon({ r, detailed = true }) {
  const [type, label] = kind(r);
  if (detailed) {
    const extension = (r.name.split(".").pop() || "").toLowerCase();
    const isDocument =
      /^docx?$/.test(extension) || /wordprocessingml|msword/.test(r.mime);
    const color =
      {
        folder: "#5f6368",
        pdf: "#ea4335",
        sheet: "#0f9d58",
        image: "#ea4335",
        media: "#a142f4",
        zip: "#78909c",
      }[type] || (isDocument ? "#4285f4" : "#7b8794");
    let symbol;
    if (type === "folder")
      symbol = h("path", {
        d: "M10 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8z",
        fill: color,
      });
    else if (type === "image")
      symbol = h(
        "g",
        null,
        h("rect", { x: 3, y: 3, width: 18, height: 18, rx: 2, fill: color }),
        h("circle", { cx: 8, cy: 8, r: 2, fill: "white" }),
        h("path", { d: "m5 18 5-6 3 3 3-4 4 7z", fill: "white" }),
      );
    else if (type === "media")
      symbol = h(
        "g",
        null,
        h("rect", { x: 2, y: 5, width: 15, height: 14, rx: 2, fill: color }),
        h("path", { d: "m17 10 5-4v12l-5-4z", fill: color }),
        h("path", { d: "m8 9 5 3-5 3z", fill: "white" }),
      );
    else {
      let content;
      if (type === "sheet")
        content = h("path", {
          d: "M7 11h10v8H7z M7 15h10 M12 11v8",
          fill: "none",
          stroke: "white",
          strokeWidth: 1.3,
        });
      else if (type === "pdf")
        content = h(
          "text",
          {
            x: 12,
            y: 17.5,
            textAnchor: "middle",
            fill: "white",
            fontFamily: "Arial, sans-serif",
            fontSize: 5.4,
            fontWeight: 700,
          },
          "PDF",
        );
      else if (type === "zip")
        content = h("path", {
          d: "M10 4h2v2h-2z M12 6h2v2h-2z M10 8h2v2h-2z M12 10h2v2h-2z M10 12h2v2h-2z M10 16h4v3h-4z",
          fill: "white",
        });
      else
        content = h("path", {
          d: "M7 12h10 M7 15h10 M7 18h7",
          stroke: "white",
          strokeWidth: 1.4,
        });
      symbol = h(
        "g",
        null,
        h("path", {
          d: "M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2Z",
          fill: color,
        }),
        h("path", { d: "M15 2v5h5Z", fill: "#000", opacity: 0.16 }),
        content,
      );
    }
    return h(
      "span",
      {
        className: "file-icon type-icon professional-icon " + type,
        title: label,
        role: "img",
        "aria-label": label,
      },
      h(
        "svg",
        { viewBox: "0 0 24 24", width: 24, height: 24, "aria-hidden": true },
        symbol,
      ),
    );
  }
  return h(
    "span",
    { className: "file-icon " + type, title: label },
    r.kind === "folder"
      ? I("folder", 20)
      : h(
          "span",
          null,
          type === "pdf"
            ? "PDF"
            : type === "sheet"
              ? "X"
              : type === "image"
                ? "IMG"
                : type === "zip"
                  ? "ZIP"
                  : type === "media"
                    ? "▶"
                    : /\.docx?$/i.test(r.name)
                      ? "W"
                      : /\.txt$/i.test(r.name)
                        ? "TXT"
                        : "DOC",
        ),
  );
}
function csrfHeaders(headers = {}) {
  let token;
  try {
    token = document.cookie
      .split("; ")
      .find((x) => x.startsWith("csrftoken="))
      ?.split("=")
      .slice(1)
      .join("=");
  } catch (e) {
    return headers;
  }
  return {
    ...(token ? { "X-CSRFToken": decodeURIComponent(token) } : {}),
    ...headers,
  };
}
async function api(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  try {
    const response = await fetch("/api/" + path, {
      credentials: "same-origin",
      cache: "no-store",
      ...options,
      signal: options.signal || controller.signal,
      headers: csrfHeaders(options.headers),
    });
    let data;
    try {
      data = await response.json();
    } catch (e) {
      const error = Error(
        "The server returned an unreadable response. Please retry.",
      );
      error.status = response.status;
      throw error;
    }
    if (!response.ok) {
      const error = Error(
        data.error || "The request could not be completed. Please retry.",
      );
      error.status = response.status;
      throw error;
    }
    return data;
  } catch (e) {
    if (e.name === "AbortError")
      throw Error("The request timed out. Please retry.");
    if (e instanceof TypeError)
      throw Error(
        "Cannot reach Unicloud. Check your connection and that the backend is running, then retry.",
      );
    throw e;
  } finally {
    clearTimeout(timer);
  }
}
const post = (path, body) =>
  api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
const initial = {
  data: null,
  loading: true,
  role: "customer",
  page: "home",
  folder: "",
  search: "",
  type: "all",
  dateFilter: "all",
  archiveView: false,
  profileMenu: false,
  settingsSection: "overview",
  sort: "modified",
  view: "list",
  recommendView: "grid",
  selected: [],
  menu: null,
  modal: null,
  notice: "",
  verificationUrl: "",
  error: "",
  busy: false,
  showPassword: false,
  mobileNav: false,
  limit: 30,
  uploads: [],
  sharePage: null,
  registering: false,
  resetToken: "",
  recoveryCodeFlow: false,
  noticeError: false,
  liveState: "polling",
};
class App extends React.Component {
  constructor(p) {
    super(p);
    this.state = { ...initial };
    this.fileInput = { current: null };
    this.searchInput = { current: null };
    this.toastTimer = null;
    this.uploadRequests = [];
    this.lastFocus = null;
    this.modalRef = { current: null };
    this.menuRef = React.createRef();
    this.menuTrigger = null;
    this.profileTrigger = null;
    this.onHash = this.onHash.bind(this);
    this.keydown = this.keydown.bind(this);
    this.liveSocket = null;
    this.liveReconnectTimer = null;
    this.liveReconnectAttempt = 0;
    this.liveRefreshPending = false;
    this.unmounted = false;
    this.officePreviewRequest = null;
    this.officePreviewUrl = null;
  }
  componentDidMount() {
    window.addEventListener("hashchange", this.onHash);
    document.addEventListener("keydown", this.keydown);
    const params = new URLSearchParams(location.search);
    const verifyToken = params.get("verify");
    const resetToken = params.get("reset");
    if (verifyToken || resetToken) {
      history.replaceState(null, "", location.pathname + location.hash);
      if (resetToken) this.setState({ recovering: true, resetToken });
      if (verifyToken) this.verifyEmail(verifyToken);
    }
    this.onHash();
    this.refresh(true);
    this.timer = setInterval(() => {
      if (
        this.state.data &&
        !this.state.busy &&
        !document.hidden &&
        (!this.liveSocket || this.liveSocket.readyState !== 1)
      )
        this.refresh(false);
    }, 12000);
  }
  componentDidUpdate(previousProps, previous) {
    if (previous.data?.user.id !== this.state.data?.user.id) {
      if (this.state.data) this.connectLive();
      else this.stopLive();
    }
    if (previous.busy && !this.state.busy && this.liveRefreshPending) {
      this.liveRefreshPending = false;
      this.refresh(false);
    }
    if (
      previous.modal !== this.state.modal ||
      previous.mobileNav !== this.state.mobileNav
    )
      document.body.style.overflow =
        this.state.modal || this.state.mobileNav ? "hidden" : "";
    if (this.state.menu && this.state.menu !== previous.menu)
      this.menuRef.current?.querySelector("button")?.focus();
    if (this.state.profileMenu && !previous.profileMenu)
      document.querySelector(".profile-dropdown [role=menuitem]")?.focus();
    if (this.state.mobileNav && !previous.mobileNav)
      document.querySelector(".sidebar .close-navigation")?.focus();
    if (
      previous.menu &&
      !this.state.menu &&
      !this.state.modal &&
      document.activeElement === document.body
    )
      this.menuTrigger?.focus();
    if (
      previous.profileMenu &&
      !this.state.profileMenu &&
      document.activeElement === document.body
    )
      this.profileTrigger?.focus();
    if (
      previous.mobileNav &&
      !this.state.mobileNav &&
      document.activeElement === document.body
    )
      document.querySelector(".mobile-toggle")?.focus();
    if (
      previous.page !== this.state.page ||
      previous.folder !== this.state.folder
    ) {
      const heading = document.querySelector(".content h1");
      if (heading) {
        heading.tabIndex = -1;
        heading.focus({ preventScroll: true });
        window.scrollTo(0, 0);
      }
    }
  }
  menuKeys(e) {
    const keys = ["ArrowDown", "ArrowUp", "Home", "End"];
    if (!keys.includes(e.key)) return;
    const buttons = [...e.currentTarget.querySelectorAll('[role="menuitem"]')];
    if (!buttons.length) return;
    e.preventDefault();
    const index = buttons.indexOf(document.activeElement);
    const next =
      e.key === "Home"
        ? 0
        : e.key === "End"
          ? buttons.length - 1
          : (index + (e.key === "ArrowDown" ? 1 : -1) + buttons.length) %
            buttons.length;
    buttons[next].focus();
  }
  componentWillUnmount() {
    this.unmounted = true;
    document.body.style.overflow = "";
    clearInterval(this.timer);
    this.stopLive();
    clearTimeout(this.toastTimer);
    window.removeEventListener("hashchange", this.onHash);
    document.removeEventListener("keydown", this.keydown);
    this.uploadRequests.forEach((x) => x.abort());
    if (this.officePreviewRequest) this.officePreviewRequest.abort();
    this.officePreviewRequest = null;
    if (this.officePreviewUrl) URL.revokeObjectURL(this.officePreviewUrl);
  }
  connectLive() {
    if (
      !this.state.data ||
      this.state.data.live_transport === "polling" ||
      this.unmounted ||
      typeof WebSocket === "undefined" ||
      this.liveSocket ||
      this.liveReconnectTimer
    )
      return;
    const scheme = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(scheme + "//" + location.host + "/api/live");
    this.liveSocket = socket;
    this.setState({ liveState: "connecting" });
    socket.onopen = () => {
      this.liveReconnectAttempt = 0;
      this.setState({ liveState: "live" });
    };
    socket.onmessage = (message) => {
      let payload;
      try {
        payload = JSON.parse(message.data);
      } catch {
        socket.close(1002, "Invalid update");
        return;
      }
      if (payload.type !== "changed") {
        socket.close(1002, "Unexpected update");
        return;
      }
      if (this.state.busy) this.liveRefreshPending = true;
      else this.refresh(false);
    };
    socket.onerror = () => socket.close();
    socket.onclose = () => {
      if (this.liveSocket === socket) this.liveSocket = null;
      if (!this.state.data || this.unmounted) return;
      this.setState({ liveState: "polling" });
      const delay = Math.min(30000, 1000 * 2 ** this.liveReconnectAttempt);
      this.liveReconnectAttempt = Math.min(this.liveReconnectAttempt + 1, 5);
      this.liveReconnectTimer = setTimeout(() => {
        this.liveReconnectTimer = null;
        this.connectLive();
      }, delay);
    };
  }
  stopLive() {
    clearTimeout(this.liveReconnectTimer);
    this.liveReconnectTimer = null;
    const socket = this.liveSocket;
    this.liveSocket = null;
    if (socket) {
      socket.onclose = null;
      socket.close();
    }
    this.liveReconnectAttempt = 0;
    if (!this.unmounted && this.state.liveState !== "polling")
      this.setState({ liveState: "polling" });
  }
  keydown(e) {
    if (e.key === "Escape") {
      if (this.state.modal && !this.state.busy) this.closeModal();
      else this.setState({ menu: null, mobileNav: false, profileMenu: false });
    }
    if (
      e.key === "/" &&
      !/INPUT|TEXTAREA|SELECT/.test(e.target.tagName) &&
      !this.state.modal &&
      !this.state.mobileNav &&
      !this.state.menu &&
      !this.state.profileMenu
    ) {
      e.preventDefault();
      this.searchInput.current && this.searchInput.current.focus();
    }
    if (e.key === "Tab" && !this.state.modal && this.state.mobileNav) {
      const sidebar = document.querySelector(".sidebar");
      const buttons = [...sidebar.querySelectorAll("button:not([disabled])")];
      if (
        (e.shiftKey && document.activeElement === buttons[0]) ||
        (!e.shiftKey && document.activeElement === buttons[buttons.length - 1])
      ) {
        e.preventDefault();
        buttons[e.shiftKey ? buttons.length - 1 : 0].focus();
      }
    }
    if (e.key === "Tab" && (this.state.menu || this.state.profileMenu))
      this.setState({ menu: null, profileMenu: false });
    if (e.key === "Tab" && this.state.modal && this.modalRef.current) {
      const els = Array.from(
        this.modalRef.current.querySelectorAll(
          "button:not([disabled]), input:not([disabled]),select:not([disabled]),a[href],textarea:not([disabled])",
        ),
      );
      if (
        els.length &&
        ((e.shiftKey && document.activeElement === els[0]) ||
          (!e.shiftKey && document.activeElement === els[els.length - 1]))
      ) {
        e.preventDefault();
        els[e.shiftKey ? els.length - 1 : 0].focus();
      }
    }
  }
  onHash() {
    const raw = location.hash.slice(1);
    if (raw.startsWith("/share/")) {
      const id = raw.split("/")[2];
      this.setState({
        sharePage: { id, loading: true },
        shareGrant: null,
        error: "",
      });
      api("public/" + encodeURIComponent(id))
        .then((x) => this.setState({ sharePage: { id, ...x } }))
        .catch((e) => this.setState({ sharePage: { id, error: e.message } }));
      return;
    }
    const [, p, f] = raw.split("/");
    const page = [
      "home",
      "drive",
      "shared",
      "trash",
      "settings",
      "profile",
      "activity",
      "notifications",
      "users",
      "storage",
      "adminfiles",
      "adminshares",
    ].includes(p)
      ? p
      : "home";
    this.setState({
      sharePage: null,
      error: "",
      page,
      folder: f || "",
      search: "",
      type: "all",
      dateFilter: "all",
      selected: [],
      menu: null,
      mobileNav: false,
      limit: 30,
    });
  }
  nav(p, f = "") {
    this.setState({ profileMenu: false });
    const url = "#/" + p + (f ? "/" + f : "");
    if (location.hash === url)
      this.setState({
        page: p,
        folder: f,
        search: "",
        selected: [],
        menu: null,
      });
    else location.hash = url;
  }
  async refresh(first = false) {
    try {
      const d = await api("state");
      this.setState({
        data: d,
        loading: false,
        connectionError: "",
        startupError: "",
      });
    } catch (e) {
      if (e.status === 401)
        this.setState({
          data: null,
          loading: false,
          startupError: "",
          connectionError: "",
          error: this.state.data
            ? "Your session ended. Please sign in again."
            : "",
        });
      else if (first)
        this.setState({ loading: false, startupError: e.message });
      else this.setState({ connectionError: e.message });
    }
  }
  async verifyEmail(token) {
    try {
      const result = await post("verify-email", { token });
      this.setState({ notice: result.message, noticeError: false });
    } catch (e) {
      this.setState({ notice: e.message, noticeError: true });
    }
  }
  notify(msg, error = false) {
    clearTimeout(this.toastTimer);
    this.setState({ notice: msg, noticeError: error });
    this.toastTimer = setTimeout(() => this.setState({ notice: "" }), 4200);
  }
  async login(e) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    this.setState({ busy: true, error: "" });
    try {
      await post("login", {
        email: f.get("email"),
        password: f.get("password"),
        role: this.state.role,
      });
      await this.refresh();
      this.nav("home");
    } catch (e) {
      this.setState({ error: e.message });
    } finally {
      this.setState({ busy: false });
    }
  }
  async register(e) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const password = form.get("password");
    if (password !== form.get("confirmPassword")) {
      this.setState({ error: "Passwords do not match." });
      return;
    }
    this.setState({ busy: true, error: "", notice: "" });
    try {
      const result = await post("register", {
        name: form.get("name"),
        email: form.get("email"),
        password,
      });
      this.setState({
        registering: false,
        notice: result.message,
        noticeError: false,
        verificationUrl: result.verification_url || "",
      });
    } catch (e) {
      this.setState({ error: e.message });
    } finally {
      this.setState({ busy: false });
    }
  }
  async logout() {
    try {
      await post("logout", {});
      this.setState({
        data: null,
        recoveryCode: null,
        profileMenu: false,
        modal: null,
        menu: null,
        search: "",
        selected: [],
      });
      this.nav("home");
    } catch (e) {
      this.notify(e.message, true);
    }
  }
  openModal(type, r = null) {
    if (this.officePreviewRequest) this.officePreviewRequest.abort();
    if (this.officePreviewUrl) URL.revokeObjectURL(this.officePreviewUrl);
    this.officePreviewRequest = null;
    this.officePreviewUrl = null;
    this.lastFocus = document.activeElement;
    this.setState(
      {
        modal: { type, r },
        menu: null,
        error: "",
        officePreviewLoading: false,
        officePreviewError: "",
        officePreviewUrl: "",
      },
      () => {
        const el = this.modalRef.current;
        const focus =
          el &&
          (el.querySelector("input:not([readonly]),select,textarea") ||
            el.querySelector("button"));
        if (focus) focus.focus();
        if (type === "preview" && isOfficeDocument(r))
          this.loadOfficePreview(r);
      },
    );
  }
  async loadOfficePreview(r) {
    const controller = new AbortController();
    let timedOut = false;
    const timeout = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, 45000);
    this.officePreviewRequest = controller;
    this.setState({
      officePreviewLoading: true,
      officePreviewError: "",
      officePreviewUrl: "",
    });
    try {
      const response = await fetch(
        "/api/items/" + encodeURIComponent(r.id) + "/preview?format=pdf",
        {
          credentials: "same-origin",
          cache: "no-store",
          signal: controller.signal,
        },
      );
      if (!response.ok) {
        let message = "Office preview could not be created.";
        try {
          const data = await response.json();
          if (data.error) message = data.error;
        } catch (error) {
          if (!(error instanceof SyntaxError)) throw error;
        }
        throw Error(message);
      }
      if (
        !/^application\/pdf(?:;|$)/i.test(
          response.headers.get("Content-Type") || "",
        )
      ) {
        throw Error("The preview service returned an unsupported format.");
      }
      const url = URL.createObjectURL(await response.blob());
      if (
        controller.signal.aborted ||
        this.state.modal?.type !== "preview" ||
        this.state.modal.r?.id !== r.id
      ) {
        URL.revokeObjectURL(url);
        return;
      }
      this.officePreviewUrl = url;
      this.setState({ officePreviewUrl: url });
    } catch (error) {
      if (error.name === "AbortError") {
        if (
          timedOut &&
          this.officePreviewRequest === controller &&
          !this.unmounted
        )
          this.setState({
            officePreviewError: "Office preview timed out. Retry the preview.",
          });
        return;
      }
      this.setState({
        officePreviewError:
          error instanceof TypeError
            ? "Cannot reach the preview service. Check your connection and retry."
            : error.message,
      });
    } finally {
      clearTimeout(timeout);
      if (this.officePreviewRequest === controller && !this.unmounted) {
        this.officePreviewRequest = null;
        this.setState({ officePreviewLoading: false });
      }
    }
  }
  closeModal() {
    if (this.officePreviewRequest) this.officePreviewRequest.abort();
    if (this.officePreviewUrl) URL.revokeObjectURL(this.officePreviewUrl);
    this.officePreviewRequest = null;
    this.officePreviewUrl = null;
    this.setState({
      officePreviewLoading: false,
      officePreviewError: "",
      officePreviewUrl: "",
    });
    this.setState({ modal: null, error: "" }, () => {
      if (this.lastFocus && document.contains(this.lastFocus))
        this.lastFocus.focus();
    });
  }
  async mutate(path, body, message) {
    this.setState({ busy: true, error: "", menu: null });
    try {
      const result = await post(path, body);
      await this.refresh();
      this.setState({ modal: null, selected: [] });
      this.notify(message);
      return result;
    } catch (e) {
      this.setState({ error: e.message });
      this.notify(e.message, true);
      return null;
    } finally {
      this.setState({ busy: false });
    }
  }
  async upload(files) {
    if (!files.length || this.state.busy) return;
    const replacement = this.uploadReplacement;
    this.uploadReplacement = null;
    const parent = replacement
      ? replacement.parent
      : this.state.page === "drive"
        ? this.state.folder || ""
        : "";
    let failedCount = 0;
    this.setState({ uploads: [], menu: null, busy: true });
    for (const file of Array.from(files)) {
      const id = Math.random().toString(36).slice(2),
        controller = new AbortController();
      this.uploadRequests.push(controller);
      this.setState((v) => ({
        uploads: [
          ...v.uploads,
          {
            id,
            name: file.webkitRelativePath || file.name,
            file,
            progress: 0,
            status: "Uploading",
          },
        ],
      }));
      const update = (data) =>
        this.setState((v) => ({
          uploads: v.uploads.map((x) => (x.id === id ? { ...x, ...data } : x)),
        }));
      const name = replacement ? replacement.name : file.name;
      const cacheKey =
        "unicloud-upload:" +
        this.state.data.user.id +
        ":" +
        parent +
        ":" +
        name +
        ":" +
        file.size +
        ":" +
        file.lastModified +
        ":" +
        (file.webkitRelativePath || "");
      try {
        if (file.size > 20 * 1024 * 1024)
          throw Error("Maximum file size is 20 MB");
        const request = async (path, options = {}) => {
          const response = await fetch("/api/" + path, {
            credentials: "same-origin",
            signal: controller.signal,
            ...options,
            headers: csrfHeaders(options.headers),
          });
          const data = await response.json();
          if (!response.ok) {
            const e = Error(data.error || "Upload failed");
            e.status = response.status;
            throw e;
          }
          return data;
        };
        const json = (path, data) =>
          request(path, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
          });
        let job = null,
          cached = localStorage.getItem(cacheKey);
        if (cached) {
          try {
            job = await request(
              "uploads/status?id=" + encodeURIComponent(cached),
            );
          } catch (e) {
            if (e.status !== 404) throw e;
            localStorage.removeItem(cacheKey);
          }
        }
        if (!job) {
          const spec = {
            name,
            size: file.size,
            parent,
            path: file.webkitRelativePath || "",
            replace: Boolean(replacement),
          };
          try {
            job = await json("uploads/start", spec);
          } catch (e) {
            if (
              e.status !== 409 ||
              !window.confirm(
                name +
                  " already exists. Replace it and keep the previous version?",
              )
            )
              throw e;
            job = await json("uploads/start", { ...spec, replace: true });
          }
          localStorage.setItem(cacheKey, job.id);
        }
        let offset = job.complete ? file.size : job.offset;
        while (offset < file.size) {
          let complete = false;
          for (let attempt = 0; attempt < 3 && !complete; attempt++) {
            try {
              const result = await request(
                "uploads/chunk?id=" +
                  encodeURIComponent(job.id) +
                  "&offset=" +
                  offset,
                {
                  method: "POST",
                  body: file.slice(
                    offset,
                    Math.min(offset + 1024 * 1024, file.size),
                  ),
                },
              );
              offset = result.offset;
              complete = true;
            } catch (e) {
              if (controller.signal.aborted || attempt === 2) throw e;
              update({ status: "Reconnecting..." });
              const current = await request(
                "uploads/status?id=" + encodeURIComponent(job.id),
              );
              offset = current.offset;
            }
          }
          update({
            progress: Math.round((offset / Math.max(1, file.size)) * 100),
            status: "Uploading",
          });
        }
        if (!job.complete) await json("uploads/finish", { id: job.id });
        localStorage.removeItem(cacheKey);
        update({ progress: 100, status: "Saved" });
      } catch (e) {
        failedCount++;
        update({
          status: controller.signal.aborted
            ? "Paused - retry to resume"
            : e.message,
          failed: true,
        });
      } finally {
        this.uploadRequests = this.uploadRequests.filter(
          (x) => x !== controller,
        );
      }
    }
    await this.refresh();
    this.setState({ busy: false });
    this.notify(
      failedCount
        ? failedCount +
            " of " +
            files.length +
            " file(s) were not saved. Retry failed uploads or check the server connection."
        : "Upload queue finished. Review each file status.",
      failedCount > 0,
    );
  }
  toggle(id) {
    this.setState((s) => ({
      selected: s.selected.includes(id)
        ? s.selected.filter((x) => x !== id)
        : [...s.selected, id],
    }));
  }
  isInsideSelectedFolder(id) {
    const selected = new Set(this.state.selected);
    const items = new Map(this.state.data.items.map((item) => [item.id, item]));
    const seen = new Set();
    let item = items.get(id);
    while (item && !seen.has(item.id)) {
      if (selected.has(item.id)) return true;
      seen.add(item.id);
      item = items.get(item.parent);
    }
    return false;
  }
  async emptyTrash() {
    const d = this.state.data;
    this.setState({ busy: true });
    let failures = 0;
    for (const r of d.items.filter(
      (x) => x.trash && !d.items.some((p) => p.id === x.parent && p.trash),
    )) {
      try {
        await post("action", { id: r.id, action: "purge" });
      } catch (e) {
        failures++;
      }
    }
    await this.refresh();
    this.setState({ busy: false, modal: null, selected: [] });
    this.notify(
      failures ? "Some items could not be removed." : "Trash emptied",
      !!failures,
    );
  }
  async bulkAction(action, extra = {}) {
    if (this.state.busy) return;
    const selected = new Set(this.state.selected),
      items = new Map(this.state.data.items.map((r) => [r.id, r]));
    const ids = [...selected].filter((id) => {
        const seen = new Set([id]);
        let parent = items.get(id)?.parent;
        while (parent && !seen.has(parent)) {
          if (selected.has(parent)) return false;
          seen.add(parent);
          parent = items.get(parent)?.parent;
        }
        return true;
      }),
      failed = [];
    this.setState({ busy: true, error: "" });
    try {
      for (const id of ids) {
        try {
          await post("action", { id, action, ...extra });
        } catch (e) {
          failed.push(id);
        }
      }
      await this.refresh();
      this.setState({ selected: failed, modal: null });
      this.notify(
        failed.length
          ? failed.length +
              " item(s) could not be updated. They remain selected; retry when ready."
          : "Selected items updated",
        failed.length > 0,
      );
    } finally {
      this.setState({ busy: false });
    }
  }
  async bulkTrash() {
    return this.bulkAction("trash");
  }
  menuFor(r) {
    const isTrash = r.trash;
    const actions = isTrash
      ? [
          ["Restore", "check", "restore"],
          ["Delete permanently", "trash", "purge"],
        ]
      : [
          ...(r.kind === "file"
            ? [
                ["Preview", "eye", "preview"],
                ["Download", "download", "download"],
                ["Share link", "share", "share"],
                ["Make a copy", "file", "copy"],
                ["Replace file", "upload", "replace"],
                ["Version history", "clock", "versions"],
              ]
            : [
                ["Open folder", "folder", "open"],
                ["Share folder", "share", "share"],
                ["Make a copy", "file", "copy"],
              ]),
          ["File details", "file", "details"],
          ["Rename", "file", "rename"],
          ["Move", "folder", "move"],
          [r.pinned ? "Unpin" : "Pin", "star", "pin"],
          [
            r.archived ? "Unarchive" : "Archive",
            "folder",
            r.archived ? "unarchive" : "archive",
          ],
          ["Move to trash", "trash", "trash"],
        ];
    return ReactDOM.createPortal(
      h(
        "div",
        {
          className: "row-menu",
          role: "menu",
          style: this.state.menuPos,
          ref: this.menuRef,
          "aria-label": "Actions for " + r.name,
          onKeyDown: (e) => this.menuKeys(e),
          onClick: (e) => e.stopPropagation(),
        },
        h("div", { className: "menu-heading" }, "File actions"),
        actions.map(([label, ic, a]) =>
          h(
            "button",
            {
              key: a,
              role: "menuitem",
              "aria-label": label,
              "aria-describedby": "action-description-" + r.id + "-" + a,
              onClick: () => {
                this.setState({ menu: null });
                if (a === "replace") {
                  this.uploadReplacement = r;
                  this.fileInput.current.click();
                } else if (a === "versions") this.showVersions(r);
                else if (a === "open") this.nav("drive", r.id);
                else if (a === "download") this.download(r);
                else if (["pin", "restore", "archive", "unarchive"].includes(a))
                  this.mutate(
                    "action",
                    { id: r.id, action: a },
                    a === "pin"
                      ? "Pinned status updated"
                      : a === "restore"
                        ? "Item restored"
                        : a === "archive"
                          ? "Item archived"
                          : "Item unarchived",
                  );
                else this.openModal(a, r);
              },
            },
            I(ic),
            h(
              "span",
              null,
              label,
              h(
                "small",
                { id: "action-description-" + r.id + "-" + a },
                {
                  replace: "Upload a replacement and keep history",
                  versions: "Restore or remove earlier versions",
                  details: "See file size, dates and owner",
                  preview: "Open a preview",
                  download: "Save to your device",
                  share: "Create a link to share this file",
                  copy: "Create a separate duplicate",
                  rename: "Change the item name",
                  move: "Choose a destination folder",
                  pin: "Show in pinned folders",
                  archive: "Keep safely outside your active drive",
                  unarchive: "Return to your active drive",
                  trash: "Move to Trash; restore later",
                  restore: "Return this item to your drive",
                  purge: "Permanently delete this item",
                  open: "Browse this folder",
                }[a],
              ),
            ),
          ),
        ),
      ),
      document.body,
    );
  }
  download(r) {
    const a = document.createElement("a");
    a.href = "/api/items/" + r.id + "/download";
    a.download = r.name;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }
  previewFailed(r) {
    this.setState((v) => ({
      previewErrors: { ...v.previewErrors, [r.id]: true },
    }));
  }
  thumbnail(r) {
    if (this.state.previewErrors?.[r.id])
      return h(
        "div",
        { className: "preview-fallback" },
        h(FileIcon, { r }),
        h("small", null, "Preview unavailable"),
      );
    if (["image/png", "image/jpeg", "image/gif", "image/webp"].includes(r.mime))
      return h("img", {
        src: "/api/items/" + r.id + "/preview",
        alt: r.name,
        onError: () => this.previewFailed(r),
        loading: "lazy",
      });
    if (r.mime === "application/pdf")
      return h("iframe", {
        title: "Preview of " + r.name,
        src: "/api/items/" + r.id + "/preview#toolbar=0&navpanes=0&view=FitH",
        tabIndex: -1,
        loading: "lazy",
      });
    return h(
      "div",
      { className: "paper-preview " + kind(r)[0] },
      h(FileIcon, { r }),
      h("strong", null, r.name),
      h("span", { className: "paper-line" }),
      h("span", { className: "paper-line short" }),
      h("span", { className: "paper-line" }),
    );
  }
  table(rows, admin = false) {
    const shown = rows.slice(0, this.state.limit);
    return h(
      "div",
      {
        className: "table-wrap",
        role: "region",
        "aria-label": "Files table",
        tabIndex: 0,
      },
      h(
        "table",
        {
          className: admin
            ? "files-table admin-files"
            : "files-table customer-files",
        },
        h(
          "thead",
          null,
          h(
            "tr",
            null,
            !admin &&
              h(
                "th",
                { className: "checkcol", scope: "col" },
                h("input", {
                  type: "checkbox",
                  "aria-label": "Select visible files",
                  checked:
                    shown.length > 0 &&
                    shown.every((r) => this.state.selected.includes(r.id)),
                  onChange: (e) =>
                    this.setState({
                      selected: e.target.checked ? shown.map((r) => r.id) : [],
                    }),
                }),
              ),
            [
              "File name",
              "Owner",
              "Date uploaded",
              "Last modified",
              "File size",
            ].map((x, i) =>
              h(
                "th",
                { key: x, scope: "col" },
                h(
                  "button",
                  {
                    className: "table-sort",
                    onClick: () =>
                      this.setState({
                        sort: ["name", "owner", "created", "modified", "size"][
                          i
                        ],
                      }),
                  },
                  x,
                ),
              ),
            ),
            !admin &&
              h(
                "th",
                { scope: "col" },
                h("span", { className: "sr-only" }, "File actions"),
              ),
          ),
        ),
        h(
          "tbody",
          null,
          shown.map((r) =>
            h(
              "tr",
              { key: r.id },
              !admin &&
                h(
                  "td",
                  null,
                  h("input", {
                    type: "checkbox",
                    "aria-label": "Select " + r.name,
                    checked: this.state.selected.includes(r.id),
                    onChange: () => this.toggle(r.id),
                  }),
                ),
              h(
                "td",
                null,
                h(
                  "button",
                  {
                    className: "file-name",
                    onClick: () =>
                      admin
                        ? this.openModal("details", r)
                        : r.trash
                          ? this.openModal("details", r)
                          : r.kind === "folder"
                            ? this.nav("drive", r.id)
                            : this.openModal("preview", r),
                  },
                  h(FileIcon, { r, detailed: !admin }),
                  h(
                    "span",
                    null,
                    h("strong", null, r.name),
                    h(
                      "small",
                      null,
                      r.trash
                        ? "In trash"
                        : r.kind === "folder"
                          ? "Folder"
                          : kind(r)[1],
                    ),
                  ),
                ),
              ),
              h(
                "td",
                null,
                h(
                  "span",
                  { className: "owner" },
                  h(
                    "span",
                    { className: "mini-avatar" },
                    (admin
                      ? (
                          this.state.data.users.find((u) => u.id === r.owner) ||
                          {}
                        ).name || "U"
                      : this.state.data.user.name
                    ).slice(0, 1),
                  ),
                  admin
                    ? (
                        this.state.data.users.find((u) => u.id === r.owner) ||
                        {}
                      ).name || "Unknown"
                    : this.state.data.user.name,
                ),
              ),
              h("td", null, date(r.created)),
              h("td", null, date(r.modified)),
              h("td", null, r.kind === "folder" ? "\u2014" : bytes(r.size)),
              !admin &&
                h(
                  "td",
                  { className: "menu-cell" },
                  iconbtn("dots", "Actions for " + r.name, (e) => {
                    this.menuTrigger = e.currentTarget;
                    const b = e.currentTarget.getBoundingClientRect();
                    this.setState({
                      menu: this.state.menu === r.id ? null : r.id,
                      menuPos: {
                        top: Math.max(8, Math.min(b.top, innerHeight - 590)),
                        right: Math.max(8, innerWidth - b.right),
                      },
                    });
                  }),
                  this.state.menu === r.id && this.menuFor(r),
                ),
            ),
          ),
        ),
      ),
      rows.length === 0 &&
        this.empty(
          "No files to display",
          this.state.search
            ? "Try a different search."
            : "Your files will appear here.",
        ),
      rows.length > shown.length &&
        btn(
          "Load more",
          () => this.setState((s) => ({ limit: s.limit + 30 })),
          "secondary",
        ),
    );
  }
  empty(title, text, action) {
    return h(
      "div",
      { className: "empty" },
      h("div", { className: "empty-icon" }, I("folder", 28)),
      h("strong", null, title),
      h("p", null, text),
      action,
    );
  }
  cards(rows) {
    return h(
      "div",
      { className: "file-grid" },
      rows.map((r) =>
        h(
          "article",
          {
            className:
              "file-card" +
              (this.state.selected.includes(r.id) ? " selected" : ""),
            key: r.id,
          },
          this.state.data.user.role === "customer" &&
            h(
              "label",
              { className: "card-select" },
              h("input", {
                type: "checkbox",
                "aria-label": "Select " + r.name,
                checked: this.state.selected.includes(r.id),
                onChange: () => this.toggle(r.id),
              }),
            ),
          h(
            "button",
            {
              className: "thumbnail",
              "aria-label":
                (r.kind === "folder" ? "Open folder " : "Preview ") + r.name,
              onClick: () =>
                r.kind === "folder"
                  ? this.nav("drive", r.id)
                  : this.openModal("preview", r),
            },
            this.thumbnail(r),
          ),
          h(
            "div",
            { className: "card-caption" },
            h(
              "div",
              { className: "min-w-0" },
              h(
                "button",
                {
                  className: "card-title",
                  onClick: () =>
                    r.kind === "folder"
                      ? this.nav("drive", r.id)
                      : this.openModal("preview", r),
                },
                r.name,
              ),
              h("small", null, "Updated " + date(r.modified)),
            ),
            h(
              "div",
              { className: "menu-cell" },
              iconbtn("dots", "Actions for " + r.name, (e) => {
                this.menuTrigger = e.currentTarget;
                const b = e.currentTarget.getBoundingClientRect();
                this.setState({
                  menu: this.state.menu === r.id ? null : r.id,
                  menuPos: {
                    top: Math.max(8, Math.min(b.top, innerHeight - 590)),
                    right: Math.max(8, innerWidth - b.right),
                  },
                });
              }),
              this.state.menu === r.id && this.menuFor(r),
            ),
          ),
        ),
      ),
    );
  }
  storageBar(d) {
    const arr = [
      ["Documents", "#3d9bf2"],
      ["Media", "#6962ee"],
      ["Compressed", "#9254e8"],
      ["Other", "#c53be5"],
    ];
    const sums = [0, 0, 0, 0];
    d.items
      .filter((r) => r.kind === "file")
      .forEach((r) => {
        const k = kind(r)[0];
        sums[
          ["pdf", "doc", "sheet"].includes(k)
            ? 0
            : ["image", "media"].includes(k)
              ? 1
              : k === "zip"
                ? 2
                : 3
        ] += r.size;
      });
    return h(
      "div",
      { className: "storage-strip" },
      h(
        "div",
        { className: "section-head" },
        h("strong", null, "Storage usage"),
        h(
          "span",
          { className: "muted" },
          bytes(d.used) + " of " + bytes(d.user.quota) + " used",
        ),
      ),
      h(
        "div",
        {
          className: "segments",
          role: "meter",
          "aria-label": "Storage usage",
          "aria-valuemin": 0,
          "aria-valuemax": d.user.quota,
          "aria-valuenow": d.used,
        },
        arr.map(([n, c], i) =>
          h("span", {
            key: n,
            title: n + ": " + bytes(sums[i]),
            style: {
              width:
                Math.min(100, (sums[i] / Math.max(1, d.user.quota)) * 100) +
                "%",
              background: c,
            },
          }),
        ),
      ),
      h(
        "div",
        { className: "legend" },
        [...arr, ["Free", "#e7eaed"]].map(([n, c]) =>
          h("span", { key: n }, h("i", { style: { background: c } }), n),
        ),
      ),
    );
  }
  sidebar(d, admin) {
    const nav = admin
      ? [
          ["home", "home", "Overview"],
          ["users", "users", "User management"],
          ["adminfiles", "file", "File metadata"],
          ["storage", "drive", "Storage"],
          ["adminshares", "share", "Sharing"],
          ["activity", "activity", "Activity logs"],
        ]
      : [
          ["home", "home", "Home"],
          ["drive", "drive", "My Drive"],
          ["shared", "share", "Shared Files"],
          ["trash", "trash", "Trash"],
        ];
    return h(
      "div",
      {
        id: "main-navigation",
        className: "sidebar " + (this.state.mobileNav ? "mobile-open" : ""),
        role: this.state.mobileNav ? "dialog" : undefined,
        "aria-modal": this.state.mobileNav ? true : undefined,
        "aria-label": "Main navigation",
      },
      h(
        "div",
        { className: "brand" },
        h("img", { src: "/assets/logo.svg", alt: "" }),
        h("strong", null, "Unicloud"),
        admin && h("span", { className: "brand-role" }, "Admin"),
      ),
      this.state.mobileNav &&
        iconbtn(
          "close",
          "Close navigation",
          () => this.setState({ mobileNav: false }),
          { className: "icon-btn close-navigation" },
        ),
      h(
        "nav",
        { "aria-label": "Main navigation" },
        nav.map(([p, i, l]) =>
          h(
            "button",
            {
              key: p,
              className: "nav-link " + (this.state.page === p ? "active" : ""),
              onClick: () => this.nav(p),
              "aria-current": this.state.page === p ? "page" : undefined,
            },
            I(i),
            l,
          ),
        ),
      ),
      !admin &&
        h(
          "div",
          { className: "pinned" },
          h("div", { className: "sidebar-label" }, "Pinned folders"),
          d.items
            .filter(
              (r) => r.kind === "folder" && r.pinned && !r.trash && !r.archived,
            )
            .map((r) =>
              h(
                "button",
                {
                  key: r.id,
                  className: "nav-link",
                  onClick: () => this.nav("drive", r.id),
                },
                I("folder"),
                h("span", null, r.name),
              ),
            ),
          !d.items.some(
            (r) => r.kind === "folder" && r.pinned && !r.trash && !r.archived,
          ) &&
            h(
              "p",
              { className: "pin-help" },
              "Pin a folder to access it here.",
            ),
        ),
      h(
        "div",
        { className: "sidebar-bottom" },
        !admin &&
          h(
            "div",
            { className: "storage-mini" },
            h("strong", null, I("drive"), "Storage"),
            h(
              "div",
              { className: "mini-track" },
              h("i", {
                style: {
                  width:
                    Math.min(100, (d.used / Math.max(1, d.user.quota)) * 100) +
                    "%",
                },
              }),
            ),
            h(
              "span",
              null,
              bytes(d.used) + " of " + bytes(d.user.quota) + " used",
            ),
            btn("Manage storage", () => this.nav("storage"), "storage-btn"),
          ),
        h(
          "button",
          { className: "nav-link", onClick: () => this.nav("settings") },
          I("settings"),
          "Settings",
        ),
        h(
          "button",
          { className: "nav-link", onClick: () => this.logout() },
          I("logout"),
          "Sign out",
        ),
      ),
    );
  }
  header(d, admin) {
    return h(
      "header",
      { className: "topbar" },
      iconbtn(
        "menu",
        "Open navigation",
        () => this.setState((s) => ({ mobileNav: !s.mobileNav })),
        {
          className: "icon-btn mobile-toggle",
          "aria-expanded": this.state.mobileNav,
          "aria-controls": "main-navigation",
        },
      ),
      h(
        "label",
        { className: "searchbox" },
        I("search"),
        h("input", {
          ref: (el) => {
            this.searchInput.current = el;
          },
          placeholder: "Search files",
          title: "Search files and folders (press /)",
          value: this.state.search,
          onChange: (e) => {
            const text = e.target.value;
            const current = this.state.page;
            const valid = admin
              ? ["home", "adminfiles"]
              : ["home", "drive", "trash"];
            if (text && !valid.includes(current)) {
              const page = admin ? "adminfiles" : "drive";
              history.replaceState(null, "", "#/" + page);
              this.setState({
                page,
                folder: "",
                search: text,
                type: "all",
                dateFilter: "all",
                selected: [],
                limit: 30,
              });
            } else this.setState({ search: text, selected: [], limit: 30 });
          },
          "aria-label": "Search files and folders",
        }),
        this.state.search &&
          iconbtn("close", "Clear search", () => this.setState({ search: "" })),
      ),
      h(
        "div",
        { className: "top-actions profile-anchor" },

        admin
          ? iconbtn("bell", "Recent activity", () => this.nav("activity"))
          : h(
              "div",
              { className: "notification-trigger" },
              iconbtn("bell", "Notifications", () => this.nav("notifications")),
              (d.notifications || []).some((x) => !x.seen) &&
                h(
                  "span",
                  { className: "unread-count" },
                  (d.notifications || []).filter((x) => !x.seen).length,
                ),
            ),
        !admin &&
          h(
            "span",
            { className: "sr-only", role: "status", "aria-live": "polite" },
            this.state.liveState === "live"
              ? "Live updates connected."
              : this.state.data.live_transport === "polling"
                ? "Periodic refresh is active."
                : "Live updates are reconnecting; periodic refresh is active.",
          ),
        h(
          "button",
          {
            className: "avatar",
            title: d.user.name,
            "aria-label": admin ? "Account settings" : "Open profile menu",
            "aria-haspopup": !admin ? "menu" : undefined,
            "aria-expanded": !admin ? this.state.profileMenu : undefined,
            onClick: (e) => {
              this.profileTrigger = e.currentTarget;
              admin
                ? this.nav("settings")
                : this.setState((v) => ({ profileMenu: !v.profileMenu }));
            },
          },
          d.user.name[0].toUpperCase(),
        ),
        !admin &&
          this.state.profileMenu &&
          h(
            "div",
            {
              className: "profile-dropdown",
              role: "menu",
              "aria-label": "Profile menu",
              onKeyDown: (e) => this.menuKeys(e),
            },
            h(
              "div",
              { className: "profile-menu-identity" },
              h("strong", null, d.user.name),
              h("small", null, d.user.email),
            ),
            h(
              "button",
              { role: "menuitem", onClick: () => this.nav("profile") },
              I("person"),
              "Manage profile",
            ),
            h(
              "button",
              {
                role: "menuitem",
                onClick: () => {
                  this.setState({ settingsSection: "overview" });
                  this.nav("settings");
                },
              },
              I("settings"),
              "Settings",
            ),
          ),
      ),
    );
  }
  actionButtons() {
    return h(
      "div",
      { className: "actions" },
      btn(
        "Upload Files",
        () => this.fileInput.current.click(),
        "primary",
        "upload",
        { disabled: this.state.busy },
      ),
      btn(
        "Upload folder",
        () => document.getElementById("folder-upload").click(),
        "secondary",
        "folder",
        { disabled: this.state.busy },
      ),
      btn("New Folder", () => this.openModal("folder"), "secondary", "new", {
        disabled: this.state.busy,
      }),
    );
  }
  sectionHeader(title, view, onChange) {
    return h(
      "div",
      { className: "section-head" },
      h("strong", null, title),
      h(
        "div",
        { className: "view-toggle" },
        iconbtn("grid", "Grid view", () => onChange("grid"), {
          "aria-pressed": view === "grid",
          className: "icon-btn " + (view === "grid" ? "active" : ""),
        }),
        iconbtn("list", "List view", () => onChange("list"), {
          "aria-pressed": view === "list",
          className: "icon-btn " + (view === "list" ? "active" : ""),
        }),
      ),
    );
  }
  rows(d, admin) {
    let rows = d.items.filter((r) =>
      r.name.toLowerCase().includes(this.state.search.toLowerCase()),
    );
    if (this.state.type !== "all")
      rows = rows.filter((r) => kind(r)[0] === this.state.type);
    if (this.state.dateFilter !== "all")
      rows = rows.filter(
        (r) =>
          Date.now() - Date.parse(r.modified) <=
          Number(this.state.dateFilter) * 86400000,
      );
    const key = this.state.sort;
    return rows.sort((a, b) =>
      key === "size"
        ? b.size - a.size
        : ["name", "owner"].includes(key)
          ? String(a[key]).localeCompare(String(b[key]))
          : String(b[key]).localeCompare(String(a[key])),
    );
  }
  home(d) {
    const rows = this.rows(d).filter((r) => !r.trash && !r.archived),
      recent = rows.filter((r) => r.kind === "file").slice(0, 4);
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Welcome back, " + d.user.name),
          h("p", null, "Pick up where you left off in your workspace."),
        ),
        this.actionButtons(),
      ),
      this.storageBar(d),
      h(
        "section",
        { className: "recommended" },
        this.sectionHeader(
          "Recommended files you’ll need next",
          this.state.recommendView,
          (v) => this.setState({ recommendView: v }),
        ),
        recent.length
          ? this.state.recommendView === "grid"
            ? this.cards(recent)
            : this.table(recent)
          : this.empty(
              "Your workspace is ready",
              "Upload your first document, image or other file to see previews.",
              btn(
                "Upload a file",
                () => this.fileInput.current.click(),
                "secondary",
                "upload",
              ),
            ),
      ),
      h(
        "section",
        { className: "recent" },
        this.sectionHeader(
          "Continue where you left off",
          this.state.view,
          (v) => this.setState({ view: v }),
        ),
        this.state.view === "grid" && rows.length
          ? this.cards(rows.slice(0, 8))
          : this.table(rows),
      ),
    );
  }
  drive(d, trash = false) {
    let rows = this.rows(d).filter((r) =>
      trash
        ? r.trash
        : !r.trash &&
          Boolean(r.archived) === this.state.archiveView &&
          (this.state.archiveView ||
            this.state.search ||
            r.parent === this.state.folder),
    );
    if (trash)
      rows = rows.filter(
        (r) => !d.items.some((p) => p.id === r.parent && p.trash),
      );
    const trail = [];
    let p = this.state.folder;
    while (p) {
      const r = d.items.find((x) => x.id === p);
      if (!r || trail.some((x) => x.id === p)) break;
      trail.unshift(r);
      p = r.parent;
    }
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h(
            "h1",
            null,
            trash
              ? "Trash"
              : this.state.archiveView
                ? "Archived files"
                : "My Drive",
          ),
          h(
            "p",
            null,
            trash
              ? "Restore files or permanently remove them."
              : "Manage your files and folders in one place.",
          ),
        ),
        trash
          ? btn(
              "Empty trash",
              () => this.openModal("emptytrash"),
              "danger",
              "trash",
              { disabled: !rows.length || this.state.busy },
            )
          : this.actionButtons(),
      ),
      !trash &&
        h(
          "div",
          { className: "breadcrumb" },
          h("button", { onClick: () => this.nav("drive") }, "My Drive"),
          trail.map((x) =>
            h(
              "span",
              { key: x.id },
              I("chevron", 12),
              h("button", { onClick: () => this.nav("drive", x.id) }, x.name),
            ),
          ),
        ),
      h(
        "div",
        { className: "section-head filters" },
        h(
          "div",
          { className: "actions" },
          h(
            "select",
            {
              "aria-label": "File type",
              value: this.state.type,
              onChange: (e) => this.setState({ type: e.target.value }),
            },
            [
              ["all", "All types"],
              ["folder", "Folders"],
              ["pdf", "PDF"],
              ["doc", "Documents"],
              ["image", "Images"],
              ["sheet", "Spreadsheets"],
              ["media", "Media"],
              ["zip", "Archives"],
            ].map(([v, l]) => h("option", { key: v, value: v }, l)),
          ),
          h(
            "select",
            {
              "aria-label": "Sort by",
              value: this.state.sort,
              onChange: (e) => this.setState({ sort: e.target.value }),
            },
            [
              ["modified", "Last modified"],
              ["name", "Name"],
              ["size", "Size"],
              ["created", "Upload date"],
            ].map(([v, l]) => h("option", { key: v, value: v }, l)),
          ),
          !trash &&
            h(
              "select",
              {
                "aria-label": "Modified date",
                value: this.state.dateFilter,
                onChange: (e) => this.setState({ dateFilter: e.target.value }),
              },
              [
                ["all", "All dates"],
                ["7", "Last 7 days"],
                ["30", "Last 30 days"],
              ].map(([v, l]) => h("option", { key: v, value: v }, l)),
            ),
          !trash &&
            btn(
              this.state.archiveView ? "Back to My Drive" : "Archived files",
              () =>
                this.setState({
                  archiveView: !this.state.archiveView,
                  selected: [],
                  folder: "",
                }),
              "secondary",
              "folder",
            ),
          !trash &&
            this.state.selected.length === 1 &&
            d.items.find(
              (r) => r.id === this.state.selected[0] && r.kind === "file",
            ) &&
            btn(
              "Share file",
              () =>
                this.openModal(
                  "share",
                  d.items.find((r) => r.id === this.state.selected[0]),
                ),
              "primary",
              "share",
            ),
          !trash &&
            this.state.selected.length > 0 &&
            btn(
              this.state.archiveView
                ? "Unarchive selected"
                : "Archive selected",
              () =>
                this.bulkAction(
                  this.state.archiveView ? "unarchive" : "archive",
                ),
              "secondary",
              "folder",
              { disabled: this.state.busy },
            ),
          !trash &&
            this.state.selected.length > 0 &&
            btn(
              "Copy selected",
              () => this.bulkAction("copy"),
              "secondary",
              "file",
              { disabled: this.state.busy },
            ),
          !trash &&
            this.state.selected.length > 0 &&
            btn(
              "Move selected",
              () => this.openModal("bulk-move"),
              "secondary",
              "folder",
              { disabled: this.state.busy },
            ),
          !trash &&
            this.state.selected.length > 0 &&
            btn(
              "Trash " + this.state.selected.length,
              () => this.openModal("bulk"),
              "danger",
              "trash",
            ),
          trash &&
            this.state.selected.length > 0 &&
            btn(
              "Restore selected",
              () => this.bulkAction("restore"),
              "secondary",
              "folder",
              { disabled: this.state.busy },
            ),
          trash &&
            this.state.selected.length > 0 &&
            btn(
              "Delete selected",
              () => this.openModal("bulk-purge"),
              "danger",
              "trash",
              { disabled: this.state.busy },
            ),
        ),
        !trash &&
          this.sectionHeader("", this.state.view, (v) =>
            this.setState({ view: v }),
          ),
      ),
      !trash && this.state.view === "grid" && rows.length
        ? this.cards(rows.slice(0, this.state.limit))
        : this.table(rows),
      !trash &&
        h(
          "div",
          {
            className: "dropzone",
            onDragOver: (e) => e.preventDefault(),
            onDrop: (e) => {
              e.preventDefault();
              if (!this.state.busy) this.upload(e.dataTransfer.files);
            },
          },
          I("upload", 22),
          "Drag files here or ",
          h(
            "button",
            {
              onClick: () => this.fileInput.current.click(),
              disabled: this.state.busy,
            },
            "browse files",
          ),
          h("small", null, "Up to 20 MB per file"),
        ),
    );
  }
  shares(d, admin) {
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Shared files"),
          h(
            "p",
            null,
            "Files you created and shared. Copy a link or revoke access below.",
          ),
        ),
      ),
      h(
        "div",
        { className: "panel" },
        d.shares.length
          ? d.shares.map((s) => {
              const r = d.items.find((x) => x.id === s.item_id),
                active = !s.revoked && s.expires * 1000 > Date.now();
              return h(
                "div",
                { className: "share-row", key: s.id },
                admin ? I("share", 20) : r ? h(FileIcon, { r }) : I("file", 20),
                h(
                  "div",
                  { className: "grow min-w-0" },
                  h("strong", null, r ? r.name : "Removed file"),
                  h(
                    "small",
                    null,
                    (active ? "Expires " : "Inactive · ") +
                      date(s.expires * 1000) +
                      " ? " +
                      (s.download ? "View and download" : "Preview only") +
                      (s.protected ? " ? Password protected" : "") +
                      (s.recipient ? " ? Invited: " + s.recipient : ""),
                  ),
                ),
                h(
                  "span",
                  { className: "status " + (active ? "green" : "") },
                  active ? "Active" : "Inactive",
                ),
                active &&
                  !admin &&
                  btn("Copy link", () => this.copyLink(s.id), "secondary"),
                active &&
                  btn(
                    "Revoke",
                    () =>
                      this.mutate(
                        admin ? "admin/revoke" : "revoke",
                        { id: s.id },
                        "Link revoked",
                      ),
                    "danger",
                  ),
              );
            })
          : this.empty(
              "No shared files yet",
              "Use a file’s action menu to create a download link.",
            ),
      ),
    );
  }
  copyLink(id) {
    const text = location.origin + "/#/share/" + id;
    if (navigator.clipboard)
      navigator.clipboard
        .writeText(text)
        .then(() => this.notify("Link copied"))
        .catch(() => this.setState({ modal: { type: "link", url: text } }));
    else this.setState({ modal: { type: "link", url: text } });
  }
  activity(d) {
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Activity"),
          h("p", null, "Real events recorded by the server."),
        ),
      ),
      h(
        "div",
        { className: "panel" },
        d.events.length
          ? d.events.map((e) =>
              h(
                "div",
                { className: "event-row activity-row", key: e.id },
                h("div", { className: "event-icon" }, I("activity")),
                h(
                  "div",
                  { className: "grow" },
                  h(
                    "strong",
                    { title: e.action + " · " + e.target },
                    e.action + " · " + e.target,
                  ),
                  h("small", null, e.actor),
                ),
                h(
                  "span",
                  { className: "muted event-time" },
                  new Date(e.created).toLocaleString(),
                ),
              ),
            )
          : this.empty(
              "No activity yet",
              "Your actions will be recorded here.",
            ),
      ),
    );
  }
  storage(d, admin) {
    const used = admin ? d.users.reduce((n, u) => n + u.used, 0) : d.used,
      quota = admin ? d.users.reduce((n, u) => n + u.quota, 0) : d.user.quota;
    const largestFiles = d.items
      .filter((r) => r.kind === "file" && (admin || !r.trash))
      .slice()
      .sort((a, b) => b.size - a.size);
    const selected = admin
      ? []
      : d.items.filter(
          (r) => this.state.selected.includes(r.id) && r.kind === "file",
        );
    const allTrash = selected.length > 0 && selected.every((r) => r.trash);
    const hasTrash = selected.some((r) => r.trash);
    const available = Math.max(0, quota - used);
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Storage"),
          h(
            "p",
            null,
            admin
              ? "Account allocations and saved-file metadata. Private file contents are not accessible to administrators."
              : "Your actual storage usage, including Trash and saved file versions.",
          ),
          h(
            "div",
            { className: "storage-page-actions" },
            admin
              ? [
                  btn(
                    "Manage account quotas",
                    () => this.nav("users"),
                    "primary",
                    "users",
                  ),
                  btn(
                    "View file metadata",
                    () => this.nav("adminfiles"),
                    "secondary",
                    "file",
                  ),
                ]
              : [
                  btn(
                    "Browse My Drive",
                    () => this.nav("drive"),
                    "primary",
                    "drive",
                  ),
                  btn(
                    "Review Trash",
                    () => this.nav("trash"),
                    "secondary",
                    "trash",
                  ),
                  btn(
                    "Download backup",
                    () => this.downloadBackup(),
                    "secondary",
                    "download",
                  ),
                ],
          ),
        ),
      ),
      h(
        "div",
        { className: "panel storage-detail" },
        h(
          "div",
          {
            className: "donut",
            style: {
              "--percent":
                Math.min(100, (used / Math.max(1, quota)) * 100) + "%",
            },
          },
          h(
            "div",
            null,
            h("strong", null, bytes(used)),
            h("small", null, "Used"),
          ),
        ),
        h(
          "div",
          null,
          h("h2", null, bytes(quota) + " capacity"),
          h("p", null, bytes(available) + " available"),
          h(
            "p",
            { className: "muted" },
            "Storage: " +
              (d.storage === "s3" ? "Amazon S3" : "Local disk") +
              " · Database: " +
              (d.database === "postgres" ? "PostgreSQL" : "SQLite"),
          ),
          h(
            "p",
            { className: "storage-usage-caption" },
            Math.round((used / Math.max(1, quota)) * 100) +
              "% of allocated storage used",
          ),
        ),
      ),
      !admin && this.storageBar(d),
      admin &&
        h(
          "section",
          {
            className: "storage-accounts",
            "aria-labelledby": "storage-accounts-title",
          },
          h("h2", { id: "storage-accounts-title" }, "Account storage"),
          h(
            "div",
            { className: "storage-account-list" },
            d.users.map((account) =>
              h(
                "article",
                { className: "panel storage-account", key: account.id },
                h(
                  "div",
                  { className: "storage-account-heading" },
                  h(
                    "div",
                    null,
                    h("strong", null, account.name),
                    h("small", null, account.email),
                  ),
                  h(
                    "span",
                    {
                      className:
                        "status " +
                        (account.status === "active" ? "green" : ""),
                    },
                    account.status,
                  ),
                ),
                h(
                  "div",
                  {
                    className: "mini-track",
                    role: "meter",
                    "aria-label": account.name + " storage usage",
                    "aria-valuemin": 0,
                    "aria-valuemax": account.quota,
                    "aria-valuenow": account.used,
                  },
                  h("i", {
                    style: {
                      width:
                        Math.min(
                          100,
                          (account.used / Math.max(1, account.quota)) * 100,
                        ) + "%",
                    },
                  }),
                ),
                h(
                  "div",
                  { className: "storage-account-footer" },
                  h(
                    "span",
                    null,
                    bytes(account.used) + " used of " + bytes(account.quota),
                  ),
                  account.role === "customer" &&
                    btn(
                      "Manage quota",
                      () => this.openModal("user", account),
                      "secondary",
                    ),
                ),
              ),
            ),
          ),
        ),
      h(
        "div",
        { className: "storage-files-heading" },
        h("h2", null, admin ? "Largest file metadata" : "Largest files"),
        h(
          "p",
          { className: "muted" },
          admin
            ? "Select a file row to review its metadata; administrators cannot open or download customer files."
            : "Select files to organize them or move them to Trash. Files in Trash remain listed under Trash.",
        ),
      ),
      !admin &&
        selected.length > 0 &&
        h(
          "div",
          {
            className: "storage-selection-actions",
            role: "group",
            "aria-label": "Selected file actions",
          },
          h(
            "span",
            { className: "storage-selection-count" },
            selected.length + " selected",
          ),
          btn(
            "Clear selection",
            () => this.setState({ selected: [] }),
            "secondary",
          ),
          !hasTrash &&
            selected.length === 1 &&
            btn(
              "Share selected",
              () => this.openModal("share", selected[0]),
              "secondary",
              "share",
            ),
          !hasTrash &&
            btn(
              "Archive selected",
              () => this.bulkAction("archive"),
              "secondary",
              "folder",
              { disabled: this.state.busy },
            ),
          !hasTrash &&
            btn(
              "Copy selected",
              () => this.bulkAction("copy"),
              "secondary",
              "file",
              { disabled: this.state.busy },
            ),
          !hasTrash &&
            btn(
              "Move selected",
              () => this.openModal("bulk-move"),
              "secondary",
              "folder",
            ),
          allTrash
            ? btn(
                "Restore selected",
                () => this.bulkAction("restore"),
                "secondary",
                "check",
                { disabled: this.state.busy },
              )
            : !hasTrash &&
                btn(
                  "Move to Trash",
                  () => this.openModal("bulk"),
                  "danger",
                  "trash",
                  { disabled: this.state.busy },
                ),
        ),
      this.table(largestFiles, admin),
    );
  }
  settings(d) {
    if (d.user.role === "admin") return this.legacySettings(d);
    const sections = [
      ["overview", "settings", "Overview"],
      ["storage", "drive", "Storage"],
      ["activity", "activity", "Activity tracking"],
      ["backup", "download", "Backup"],
      ["security", "lock", "Security"],
      ["profile", "person", "Manage profile"],
    ];
    const active = this.state.settingsSection;
    const select = (id) =>
      id === "profile"
        ? this.nav("profile")
        : this.setState({ settingsSection: id });
    let content;
    if (active === "overview")
      content = h(
        "div",
        { className: "settings-cards" },
        sections
          .slice(1)
          .map(([id, icon, label]) =>
            h(
              "button",
              {
                key: id,
                className: "settings-card",
                onClick: () => select(id),
              },
              h("span", { className: "settings-card-icon" }, I(icon, 24)),
              h("h2", null, label),
              h(
                "p",
                null,
                {
                  storage:
                    bytes(d.used) + " of " + bytes(d.user.quota) + " used",
                  activity: "Review your recent file and account actions",
                  backup: "Download a backup of your files",
                  security: "Manage your password and signed-in sessions",
                  profile: "Update your personal information",
                }[id],
              ),
              h(
                "span",
                { className: "settings-card-footer" },
                "Open " + label.toLowerCase(),
                I("chevron"),
              ),
            ),
          ),
      );
    else if (active === "storage") content = this.storage(d, false);
    else if (active === "activity") content = this.activity(d);
    else if (active === "backup")
      content = h(
        "section",
        { className: "panel backup-panel" },
        h("span", { className: "settings-card-icon" }, I("download", 26)),
        h("h2", null, "Download your backup"),
        h(
          "p",
          null,
          "Save a ZIP containing your active and archived files, organized into their folders. Items in Trash and shared links are excluded.",
        ),
        h(
          "p",
          { className: "muted" },
          d.items.filter((r) => r.kind === "file" && !r.trash).length +
            " files available to back up.",
        ),
        btn(
          this.state.backupBusy ? "Preparing backup..." : "Download backup",
          () => this.downloadBackup(),
          "primary",
          "download",
          { disabled: this.state.backupBusy },
        ),
        h(
          "small",
          { className: "backup-note" },
          "Keep this backup in a safe location. Your files stay in My Drive.",
        ),
        h("hr"),
        h("h2", null, "Restore a backup"),
        h(
          "p",
          null,
          "Import a ZIP up to 20 MB into a new folder. Existing files will not be overwritten. Expanded files must fit your available storage; maximum 2000 entries.",
        ),
        btn(
          "Choose backup ZIP",
          () => document.getElementById("restore-backup").click(),
          "secondary",
          "upload",
          { disabled: this.state.busy },
        ),
      );
    else if (active === "security")
      content = h(
        "section",
        { className: "panel settings-panel security-panel" },
        h(
          "form",
          {
            onSubmit: async (e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              const r = await this.mutate(
                "password",
                { old: f.get("old"), new: f.get("new") },
                "Password changed. Sign in again.",
              );
              if (r) this.setState({ data: null });
            },
          },
          h("h2", null, "Change password"),
          h(
            "label",
            null,
            "Current password",
            h("input", {
              type: "password",
              name: "old",
              required: true,
              autoComplete: "current-password",
            }),
          ),
          h(
            "label",
            null,
            "New password (12+ characters)",
            h("input", {
              type: "password",
              name: "new",
              required: true,
              minLength: 12,
              autoComplete: "new-password",
            }),
          ),
          h(
            "button",
            {
              className: "btn primary",
              type: "submit",
              disabled: this.state.busy,
            },
            "Update password",
          ),
        ),
        h("hr"),
        this.recoverySettings(),
        h("hr"),
        h("h2", null, "Signed-in sessions"),
        h(
          "p",
          null,
          "Sign out other sessions while keeping this browser signed in.",
        ),
        h(
          "ul",
          { className: "session-list" },
          (d.sessions || []).map((session) =>
            h(
              "li",
              { key: session.id },
              I("lock"),
              h(
                "span",
                null,
                session.current ? "This browser" : "Other signed-in session",
                h("small", null, "Expires " + date(session.expires * 1000)),
              ),
              h(
                "span",
                { className: "status" },
                session.current ? "Current" : "Active",
              ),
            ),
          ),
        ),
        btn(
          "Sign out other sessions",
          () => this.mutate("sessions/revoke", {}, "Other sessions signed out"),
          "secondary",
          "logout",
          {
            disabled:
              this.state.busy || !(d.sessions || []).some((x) => !x.current),
          },
        ),
      );
    else content = null;
    return h(
      "div",
      { className: "page-inner customer-settings" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Settings"),
          h("p", null, "Manage your storage, activity and account security."),
        ),
      ),
      h(
        "div",
        { className: "settings-layout" },
        h(
          "nav",
          { className: "settings-nav", "aria-label": "Settings sections" },
          sections.map(([id, icon, label]) =>
            h(
              "button",
              {
                key: id,
                className: active === id ? "active" : "",
                "aria-current": active === id ? "page" : undefined,
                onClick: () => select(id),
              },
              I(icon, 20),
              label,
            ),
          ),
        ),
        h("div", { className: "settings-content", key: active }, content),
      ),
    );
  }
  profile(d) {
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Manage profile"),
          h("p", null, "Keep your personal account information up to date."),
        ),
        btn(
          "Back to settings",
          () => this.nav("settings"),
          "secondary",
          "settings",
        ),
      ),
      h(
        "section",
        { className: "panel settings-panel", key: d.user.id },
        h(
          "form",
          {
            onSubmit: (e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              this.mutate("profile", { name: f.get("name") }, "Profile saved");
            },
          },
          h(
            "div",
            { className: "profile-summary" },
            h("span", { className: "avatar" }, d.user.name[0].toUpperCase()),
            h(
              "div",
              null,
              h("h2", null, d.user.name),
              h("p", null, d.user.email),
            ),
            h("span", { className: "status green" }, d.user.role),
          ),
          h("h2", null, "Personal information"),
          h(
            "label",
            null,
            "Full name",
            h("input", {
              name: "name",
              defaultValue: d.user.name,
              required: true,
              maxLength: 180,
            }),
          ),
          h(
            "label",
            null,
            "Email",
            h("input", { value: d.user.email, readOnly: true }),
          ),
          h(
            "label",
            null,
            "Role",
            h("input", { value: d.user.role, readOnly: true }),
          ),
          h(
            "button",
            {
              className: "btn primary",
              type: "submit",
              disabled: this.state.busy,
            },
            "Save changes",
          ),
        ),
      ),
    );
  }
  downloadBackup() {
    const link = document.createElement("a");
    link.href = "/api/backup";
    link.download = "Unicloud-backup.zip";
    document.body.appendChild(link);
    link.click();
    link.remove();
    this.notify("Backup requested. Your browser will manage the download.");
  }
  async showVersions(r) {
    this.openModal("versions", r);
    this.setState({ versionsLoading: true, versions: [] });
    try {
      const versions = await api("versions?id=" + encodeURIComponent(r.id));
      this.setState({ versions });
    } catch (e) {
      this.notify(e.message, true);
    } finally {
      this.setState({ versionsLoading: false });
    }
  }
  async changeVersion(action, v, r) {
    if (
      action === "delete" &&
      !window.confirm("Permanently delete this previous version?")
    )
      return;
    const result = await this.mutate(
      "versions/" + action,
      { id: v.id },
      action === "restore" ? "Version restored" : "Version deleted",
    );
    if (result) this.showVersions(r);
  }
  async restoreBackup(file) {
    if (file.size > 20 * 1024 * 1024) {
      this.notify("Backup ZIP must be 20 MB or smaller", true);
      return;
    }
    this.setState({ busy: true });
    try {
      const result = await api("restore-backup", {
        method: "POST",
        headers: { "Content-Type": "application/zip" },
        body: file,
      });
      await this.refresh();
      this.nav("drive", result.id);
      this.notify("Backup restored into a new folder");
    } catch (e) {
      this.notify(e.message, true);
    } finally {
      this.setState({ busy: false });
    }
  }
  notifications(d) {
    const rows = d.notifications || [];
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Notifications"),
          h("p", null, "File and account updates"),
        ),
        btn(
          "Mark all as read",
          () =>
            this.mutate(
              "notifications/read",
              { ids: rows.filter((x) => !x.seen).map((x) => x.id) },
              "Notifications marked as read",
            ),
          "secondary",
          null,
          { disabled: !rows.some((x) => !x.seen) },
        ),
      ),
      h(
        "div",
        { className: "panel" },
        rows.length
          ? rows.map((x) =>
              h(
                "div",
                {
                  className: "notice-row" + (x.seen ? "" : " unread"),
                  key: x.id,
                },
                I(x.seen ? "check" : "bell"),
                h(
                  "div",
                  { className: "grow" },
                  h("strong", { title: x.message }, x.message),
                  h("small", null, date(x.created)),
                ),
                !x.seen &&
                  btn(
                    "Mark read",
                    () =>
                      this.mutate(
                        "notifications/read",
                        { ids: [x.id] },
                        "Marked as read",
                      ),
                    "secondary",
                  ),
              ),
            )
          : h("p", null, "You're all caught up."),
      ),
    );
  }
  recoverySettings() {
    return h(
      "section",
      null,
      h("h2", null, "Account recovery"),
      h(
        "p",
        null,
        "Generate a single-use recovery code and save it privately. Generating another code invalidates the previous one.",
      ),
      h(
        "form",
        {
          onSubmit: async (e) => {
            e.preventDefault();
            const form = e.currentTarget;
            try {
              const r = await post("recovery/code", {
                password: new FormData(form).get("password"),
              });
              this.setState({ recoveryCode: r.code });
              form.reset();
            } catch (e) {
              this.notify(e.message, true);
            }
          },
        },
        h(
          "label",
          null,
          "Confirm current password",
          h("input", {
            name: "password",
            type: "password",
            required: true,
            autoComplete: "current-password",
          }),
        ),
        h(
          "button",
          { className: "btn secondary", type: "submit" },
          "Generate recovery code",
        ),
      ),
      this.state.recoveryCode &&
        h(
          "div",
          { className: "recovery-code" },
          h(
            "p",
            null,
            "Save this code now. It is shown only during this session.",
          ),
          h("code", null, this.state.recoveryCode),
          btn(
            "I've saved the code",
            () => this.setState({ recoveryCode: null }),
            "secondary",
          ),
        ),
    );
  }
  recoveryView() {
    const s = this.state;
    if (s.resetToken) {
      return h(
        "main",
        { className: "public-shell" },
        h(
          "section",
          { className: "panel public-card" },
          h("h1", null, "Choose a new password"),
          h("p", null, "Choose a new password for your Unicloud account."),
          h(
            "form",
            {
              onSubmit: async (e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                const password = f.get("password");
                if (password !== f.get("confirmPassword")) {
                  this.setState({ error: "Passwords do not match." });
                  return;
                }
                this.setState({ busy: true, error: "" });
                try {
                  const result = await post("password-reset/confirm", {
                    token: s.resetToken,
                    password,
                  });
                  history.replaceState(
                    null,
                    "",
                    location.pathname + location.hash,
                  );
                  this.setState({
                    recovering: false,
                    resetToken: "",
                    data: null,
                    notice: result.message,
                    noticeError: false,
                    error: "",
                  });
                } catch (e) {
                  this.setState({ error: e.message });
                } finally {
                  this.setState({ busy: false });
                }
              },
            },
            h(
              "label",
              null,
              "New password",
              h("input", {
                name: "password",
                type: "password",
                required: true,
                minLength: 12,
                maxLength: 128,
                autoComplete: "new-password",
              }),
            ),
            h(
              "label",
              null,
              "Confirm new password",
              h("input", {
                name: "confirmPassword",
                type: "password",
                required: true,
                minLength: 12,
                maxLength: 128,
                autoComplete: "new-password",
              }),
            ),
            s.error && h("p", { className: "error", role: "alert" }, s.error),
            h(
              "button",
              { className: "btn primary", type: "submit", disabled: s.busy },
              "Reset password",
            ),
          ),
          btn(
            "Back to sign in",
            () =>
              this.setState({ recovering: false, resetToken: "", error: "" }),
            "secondary",
          ),
        ),
      );
    }
    if (s.recoveryCodeFlow) {
      return h(
        "main",
        { className: "public-shell" },
        h(
          "section",
          { className: "panel public-card" },
          h("h1", null, "Reset with a recovery code"),
          h(
            "p",
            null,
            "Use the single-use code you saved in Security settings.",
          ),
          h(
            "form",
            {
              onSubmit: async (e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                this.setState({ busy: true, error: "" });
                try {
                  await post("recover", {
                    email: f.get("email"),
                    code: f.get("code"),
                    password: f.get("password"),
                  });
                  this.setState({
                    recovering: false,
                    recoveryCodeFlow: false,
                    data: null,
                    notice: "Password reset. Sign in with your new password.",
                    noticeError: false,
                  });
                } catch (e) {
                  this.setState({ error: e.message });
                } finally {
                  this.setState({ busy: false });
                }
              },
            },
            h(
              "label",
              null,
              "Account email",
              h("input", {
                name: "email",
                type: "email",
                required: true,
                autoComplete: "email",
              }),
            ),
            h(
              "label",
              null,
              "Recovery code",
              h("input", { name: "code", required: true, autoComplete: "off" }),
            ),
            h(
              "label",
              null,
              "New password",
              h("input", {
                name: "password",
                type: "password",
                required: true,
                minLength: 12,
                maxLength: 128,
                autoComplete: "new-password",
              }),
            ),
            s.error && h("p", { className: "error", role: "alert" }, s.error),
            h(
              "button",
              { className: "btn primary", type: "submit", disabled: s.busy },
              "Reset password",
            ),
          ),
          btn(
            "Use email reset instead",
            () => this.setState({ recoveryCodeFlow: false, error: "" }),
            "secondary",
          ),
          btn(
            "Back to sign in",
            () => this.setState({ recovering: false, error: "" }),
            "secondary",
          ),
        ),
      );
    }
    return h(
      "main",
      { className: "public-shell" },
      h(
        "section",
        { className: "panel public-card" },
        h("h1", null, "Reset your password"),
        h(
          "p",
          null,
          "We'll email a secure reset link if an active account matches the address.",
        ),
        h(
          "form",
          {
            onSubmit: async (e) => {
              e.preventDefault();
              const email = new FormData(e.currentTarget).get("email");
              this.setState({ busy: true, error: "", notice: "" });
              try {
                const result = await post("password-reset/request", { email });
                this.setState({ notice: result.message, noticeError: false });
              } catch (e) {
                this.setState({ error: e.message });
              } finally {
                this.setState({ busy: false });
              }
            },
          },
          h(
            "label",
            null,
            "Account email",
            h("input", {
              name: "email",
              type: "email",
              required: true,
              autoComplete: "email",
            }),
          ),
          s.error && h("p", { className: "error", role: "alert" }, s.error),
          s.notice &&
            h(
              "p",
              {
                className: s.noticeError ? "error" : "login-feedback",
                role: s.noticeError ? "alert" : "status",
              },
              s.notice,
            ),
          h(
            "button",
            { className: "btn primary", type: "submit", disabled: s.busy },
            "Send reset link",
          ),
        ),
        btn(
          "Use a recovery code instead",
          () => this.setState({ recoveryCodeFlow: true, error: "" }),
          "secondary",
        ),
        btn(
          "Back to sign in",
          () => this.setState({ recovering: false, error: "" }),
          "secondary",
        ),
      ),
    );
  }
  registrationView() {
    const s = this.state;
    return h(
      "main",
      { className: "public-shell" },
      h(
        "section",
        { className: "panel public-card" },
        h(
          "div",
          { className: "brand" },
          h("img", { src: "/assets/logo.svg", alt: "" }),
          h("strong", null, "Unicloud"),
        ),
        h("h1", null, "Create your account"),
        h("p", null, "Verify your email address to activate your account."),
        h(
          "form",
          { onSubmit: (e) => this.register(e) },
          h(
            "label",
            null,
            "Name",
            h("input", {
              name: "name",
              required: true,
              maxLength: 80,
              autoComplete: "name",
            }),
          ),
          h(
            "label",
            null,
            "Email address",
            h("input", {
              name: "email",
              type: "email",
              required: true,
              autoComplete: "email",
            }),
          ),
          h(
            "label",
            null,
            "Password",
            h("input", {
              name: "password",
              type: "password",
              required: true,
              minLength: 12,
              maxLength: 128,
              autoComplete: "new-password",
            }),
          ),
          h(
            "label",
            null,
            "Confirm password",
            h("input", {
              name: "confirmPassword",
              type: "password",
              required: true,
              minLength: 12,
              maxLength: 128,
              autoComplete: "new-password",
            }),
          ),
          s.error && h("p", { className: "error", role: "alert" }, s.error),
          h(
            "button",
            { className: "btn primary", type: "submit", disabled: s.busy },
            s.busy ? "Sending verification email…" : "Create account",
          ),
        ),
        btn(
          "Back to sign in",
          () =>
            this.setState({
              registering: false,
              error: "",
              notice: "",
              verificationUrl: "",
            }),
          "secondary",
        ),
      ),
    );
  }
  legacySettings(d) {
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h(
            "h1",
            null,
            this.state.page === "profile" ? "Manage profile" : "Settings",
          ),
          h("p", null, "Manage your account and password."),
        ),
      ),
      h(
        "div",
        { className: "panel settings-panel" },
        h(
          "form",
          {
            onSubmit: (e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              this.mutate("profile", { name: f.get("name") }, "Profile saved");
            },
          },
          h(
            "div",
            { className: "profile-summary" },
            h("span", { className: "avatar" }, d.user.name[0].toUpperCase()),
            h(
              "div",
              null,
              h("h2", null, d.user.name),
              h("p", null, d.user.email),
            ),
            h("span", { className: "status green" }, d.user.role),
          ),
          h("h2", null, "Personal information"),
          h(
            "label",
            null,
            "Full name",
            h("input", {
              name: "name",
              defaultValue: d.user.name,
              required: true,
              maxLength: 180,
            }),
          ),
          h(
            "label",
            null,
            "Email",
            h("input", { value: d.user.email, readOnly: true }),
          ),
          h(
            "label",
            null,
            "Role",
            h("input", { value: d.user.role, readOnly: true }),
          ),
          h(
            "button",
            {
              className: "btn primary",
              type: "submit",
              disabled: this.state.busy,
            },
            "Save changes",
          ),
        ),
        h("hr"),
        h(
          "form",
          {
            onSubmit: async (e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              const r = await this.mutate(
                "password",
                { old: f.get("old"), new: f.get("new") },
                "Password changed. Sign in again.",
              );
              if (r) this.setState({ data: null });
            },
          },
          h("h2", null, "Change password"),
          h(
            "label",
            null,
            "Current password",
            h("input", {
              type: "password",
              name: "old",
              required: true,
              autoComplete: "current-password",
            }),
          ),
          h(
            "label",
            null,
            "New password (12+ characters)",
            h("input", {
              type: "password",
              name: "new",
              required: true,
              minLength: 12,
              autoComplete: "new-password",
            }),
          ),
          h(
            "button",
            {
              className: "btn primary",
              type: "submit",
              disabled: this.state.busy,
            },
            "Update password",
          ),
        ),
      ),
    );
  }
  users(d) {
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "User management"),
          h("p", null, "Exactly two accounts are provisioned by the server."),
        ),
      ),
      h(
        "div",
        { className: "panel" },
        d.users.map((u) =>
          h(
            "div",
            { className: "event-row", key: u.id },
            h("span", { className: "avatar" }, u.name[0]),
            h(
              "div",
              { className: "grow" },
              h("strong", null, u.name),
              h("small", null, u.email + " · " + u.role),
            ),
            h(
              "span",
              { className: "status " + (u.status === "active" ? "green" : "") },
              u.status,
            ),
            h("span", null, bytes(u.used) + " / " + bytes(u.quota)),
            u.role === "customer" &&
              btn("Manage", () => this.openModal("user", u), "secondary"),
          ),
        ),
      ),
    );
  }
  adminHome(d) {
    return h(
      "div",
      { className: "page-inner" },
      h(
        "div",
        { className: "welcome" },
        h(
          "div",
          null,
          h("h1", null, "Administrator overview"),
          h("p", null, "Manage accounts, storage and file metadata."),
        ),
        btn("Manage users", () => this.nav("users"), "primary", "users"),
      ),
      h(
        "div",
        { className: "admin-stats" },
        [
          ["users", "Accounts", d.users.length],
          [
            "file",
            "Stored files",
            d.items.filter((r) => r.kind === "file" && !r.trash).length,
          ],
          [
            "drive",
            "Total usage",
            bytes(d.users.reduce((n, u) => n + u.used, 0)),
          ],
          [
            "share",
            "Active links",
            d.shares.filter((s) => !s.revoked && s.expires * 1000 > Date.now())
              .length,
          ],
        ].map(([ic, l, v]) =>
          h(
            "div",
            { className: "panel stat", key: l },
            I(ic, 21),
            h("small", null, l),
            h("strong", null, v),
          ),
        ),
      ),
      h(
        "section",
        null,
        h(
          "div",
          { className: "section-head" },
          h("strong", null, "Recent file metadata"),
          btn("View all", () => this.nav("adminfiles"), "secondary"),
        ),
        this.table(this.rows(d).slice(0, 8), true),
      ),
      h(
        "section",
        null,
        h(
          "div",
          { className: "section-head" },
          h("strong", null, "Recent activity"),
          btn("View logs", () => this.nav("activity"), "secondary"),
        ),
        h(
          "div",
          { className: "panel" },
          d.events
            .slice(0, 4)
            .map((e) =>
              h(
                "div",
                { className: "event-row", key: e.id },
                I("activity"),
                h(
                  "div",
                  { className: "grow" },
                  h("strong", null, e.action),
                  h("small", null, e.actor),
                ),
                h("span", { className: "muted" }, date(e.created)),
              ),
            ),
        ),
      ),
    );
  }
  modal(d) {
    const m = this.state.modal;
    if (!m) return null;
    const r = m.r;
    const labels = {
      folder: "New folder",
      rename: "Rename item",
      move: "Move item",
      copy: "Copy item",
      trash: "Move to trash?",
      purge: "Delete permanently?",
      share: "Share file or folder",
      versions: "Version history",
      preview: "File preview",
      details: "File details",
      user: "Manage customer",
      bulk: "Move selected items to trash?",
      "bulk-move": "Move selected items",
      "bulk-purge": "Delete selected items permanently?",
      emptytrash: "Empty trash?",
      link: "Share link",
    };
    let content;
    const submit = (label, fn, fields, danger = false) =>
      h(
        "form",
        {
          onSubmit: (e) => {
            e.preventDefault();
            fn(new FormData(e.currentTarget));
          },
        },
        fields,
        this.state.error && h("p", { className: "error" }, this.state.error),
        h(
          "div",
          { className: "dialog-actions" },
          btn("Cancel", () => this.closeModal(), "secondary", null, {
            disabled: this.state.busy,
          }),
          h(
            "button",
            {
              className: "btn " + (danger ? "danger" : "primary"),
              type: "submit",
              disabled: this.state.busy,
            },
            this.state.busy ? "Saving…" : label,
          ),
        ),
      );
    if (m.type === "versions")
      content = h(
        "div",
        null,
        h(
          "p",
          null,
          "Previous versions count toward storage. Restoring keeps the current file as another version.",
        ),
        this.state.versionsLoading
          ? h("p", null, "Loading versions...")
          : !(this.state.versions || []).length
            ? h("p", null, "No earlier versions yet.")
            : this.state.versions.map((v) =>
                h(
                  "div",
                  { className: "version-row", key: v.id },
                  h(
                    "span",
                    null,
                    date(v.created),
                    h("small", null, bytes(v.size)),
                  ),
                  btn(
                    "Restore",
                    () => this.changeVersion("restore", v, r),
                    "secondary",
                  ),
                  btn(
                    "Delete",
                    () => this.changeVersion("delete", v, r),
                    "danger",
                  ),
                ),
              ),
      );
    else if (m.type === "folder" || m.type === "rename" || m.type === "copy")
      content = submit(
        m.type === "folder" ? "Create folder" : "Save",
        (f) =>
          m.type === "folder"
            ? this.mutate(
                "folder",
                { name: f.get("name"), parent: this.state.folder },
                "Folder created",
              )
            : this.mutate(
                "action",
                { id: r.id, action: m.type, name: f.get("name") },
                m.type === "copy" ? "Item copied" : "File updated",
              ),
        h(
          "label",
          null,
          "Name",
          h("input", {
            name: "name",
            defaultValue:
              m.type === "folder"
                ? ""
                : m.type === "copy"
                  ? "Copy of " + r.name
                  : r.name,
            required: true,
            maxLength: 180,
            autoFocus: true,
          }),
        ),
      );
    else if (m.type === "bulk-move")
      content = submit(
        "Move selected",
        (f) => this.bulkAction("move", { parent: f.get("parent") }),
        h(
          "label",
          null,
          "Destination",
          h(
            "select",
            { name: "parent", defaultValue: "" },
            h("option", { value: "" }, "My Drive"),
            d.items
              .filter(
                (item) =>
                  item.kind === "folder" &&
                  !item.trash &&
                  !this.isInsideSelectedFolder(item.id),
              )
              .map((item) =>
                h("option", { key: item.id, value: item.id }, item.name),
              ),
          ),
        ),
      );
    else if (m.type === "bulk-purge")
      content = submit(
        "Delete permanently",
        () => this.bulkAction("purge"),
        h(
          "p",
          null,
          "Permanently delete the selected trashed items and their contents. This cannot be undone.",
        ),
        true,
      );
    else if (m.type === "move")
      content = submit(
        "Move",
        (f) =>
          this.mutate(
            "action",
            { id: r.id, action: "move", parent: f.get("parent") },
            "Item moved",
          ),
        h(
          "label",
          null,
          "Destination",
          h(
            "select",
            { name: "parent", defaultValue: r.parent },
            h("option", { value: "" }, "My Drive"),
            d.items
              .filter((x) => x.kind === "folder" && !x.trash && x.id !== r.id)
              .map((x) => h("option", { key: x.id, value: x.id }, x.name)),
          ),
        ),
      );
    else if (["trash", "purge", "bulk"].includes(m.type))
      content = submit(
        m.type === "purge" ? "Delete permanently" : "Move to trash",
        () =>
          m.type === "bulk"
            ? this.bulkTrash()
            : this.mutate(
                "action",
                { id: r.id, action: m.type },
                m.type === "purge" ? "Item deleted" : "Moved to trash",
              ),
        h(
          "p",
          null,
          m.type === "purge"
            ? "This permanently removes " +
                r.name +
                " and any contents. This cannot be undone."
            : m.type === "bulk"
              ? "Move the selected items to trash?"
              : r.name + " will be moved to trash. You can restore it later.",
        ),
        true,
      );
    else if (m.type === "emptytrash")
      content = submit(
        "Delete permanently",
        () => this.emptyTrash(),
        h(
          "p",
          null,
          "All trashed files and folders will be permanently removed. This cannot be undone.",
        ),
        true,
      );
    else if (m.type === "share")
      content = submit(
        "Create link",
        async (f) => {
          const x = await this.mutate(
            "share",
            {
              id: r.id,
              days: Number(f.get("days")),
              download: f.get("permission") !== "view",
              password: f.get("password") || "",
              recipient: f.get("recipient") || "",
            },
            "Share link created",
          );
          if (x)
            this.setState({
              modal: {
                type: "link",
                url: location.origin + "/#/share/" + x.id,
              },
            });
        },
        h(
          "div",
          null,
          h(
            "p",
            null,
            "Share access to " + r.name + " until it expires or is revoked.",
          ),
          h(
            "label",
            null,
            "Link expiry",
            h(
              "select",
              { name: "days", defaultValue: "7" },
              h("option", { value: "1" }, "1 day"),
              h("option", { value: "7" }, "7 days"),
              h("option", { value: "30" }, "30 days"),
            ),
          ),
          h(
            "p",
            { className: "muted" },
            "A localhost link works on this computer only. Deploy the backend to share across devices.",
          ),
          h(
            "label",
            null,
            "Permission",
            h(
              "select",
              { name: "permission" },
              h("option", { value: "download" }, "View and download"),
              h("option", { value: "view" }, "Preview only"),
            ),
          ),
          h(
            "label",
            null,
            "Link password (optional)",
            h("input", {
              name: "password",
              type: "password",
              minLength: 8,
              autoComplete: "new-password",
              placeholder: "At least 8 characters",
            }),
          ),
          h(
            "label",
            null,
            "Invited account (optional)",
            h("input", {
              name: "recipient",
              type: "email",
              placeholder: "Existing account email",
            }),
          ),
          h(
            "p",
            { className: "muted" },
            "Preview-only disables the download action. Viewers can still capture content they can see.",
          ),
        ),
      );
    else if (m.type === "link")
      content = h(
        "div",
        null,
        h("p", null, "Copy this URL to open the authorized download page."),
        h("input", {
          value: m.url,
          readOnly: true,
          onFocus: (e) => e.target.select(),
          "aria-label": "Share URL",
        }),
        h(
          "div",
          { className: "dialog-actions" },
          btn("Done", () => this.closeModal(), "primary"),
        ),
      );
    else if (m.type === "user")
      content = submit(
        "Save account",
        (f) =>
          this.mutate(
            "admin/user",
            {
              id: r.id,
              quota: Math.round(Number(f.get("quota")) * 1024 ** 3),
              status: f.get("status"),
            },
            "Customer updated",
          ),
        h(
          "div",
          null,
          h("p", null, r.email),
          h(
            "label",
            null,
            "Quota (GB)",
            h("input", {
              type: "number",
              name: "quota",
              min: 0,
              max: 100,
              step: 0.01,
              defaultValue: r.quota / 1024 ** 3,
              required: true,
            }),
          ),
          h(
            "label",
            null,
            "Status",
            h(
              "select",
              { name: "status", defaultValue: r.status },
              h("option", { value: "active" }, "Active"),
              h("option", { value: "suspended" }, "Suspended"),
            ),
          ),
        ),
      );
    else if (m.type === "details")
      content = h(
        "div",
        null,
        h("h2", null, r.name),
        h("p", null, "Type: " + kind(r)[1]),
        h("p", null, "Uploaded: " + date(r.created)),
        h(
          "p",
          null,
          "Owner: " +
            ((d.users || []).find((u) => u.id === r.owner)?.name ||
              d.user.name),
        ),
        h("p", null, "Size: " + bytes(r.size)),
        h("p", null, "Modified: " + date(r.modified)),
        h("p", null, "Status: " + (r.trash ? "In trash" : "Active")),
      );
    else if (m.type === "preview") {
      const url = "/api/items/" + r.id + "/preview",
        mime = r.mime;
      const img = [
        "image/png",
        "image/jpeg",
        "image/gif",
        "image/webp",
      ].includes(mime);
      content = h(
        "div",
        null,
        h(
          "div",
          { className: "preview-info" },
          h(FileIcon, { r }),
          h(
            "div",
            null,
            h("strong", null, r.name),
            h("small", null, bytes(r.size) + " · " + kind(r)[1]),
          ),
        ),
        h(
          "div",
          { className: "preview-body" },
          isOfficeDocument(r)
            ? this.state.officePreviewLoading
              ? h(
                  "p",
                  { role: "status", "aria-live": "polite" },
                  "Preparing a private PDF preview…",
                )
              : this.state.officePreviewError
                ? h(
                    "div",
                    { role: "alert" },
                    h("p", null, this.state.officePreviewError),
                    btn(
                      "Retry preview",
                      () => this.loadOfficePreview(r),
                      "secondary",
                      "refresh",
                    ),
                  )
                : this.state.officePreviewUrl
                  ? h("iframe", {
                      src: this.state.officePreviewUrl,
                      title: r.name + " PDF preview",
                      sandbox: "allow-scripts",
                    })
                  : h("p", { role: "status" }, "Preparing preview…")
            : this.state.previewErrors?.[r.id]
              ? h(
                  "p",
                  { role: "status" },
                  "This preview could not be loaded. Download the original file to view it.",
                )
              : img
                ? h("img", {
                    src: url,
                    alt: r.name,
                    onError: () => this.previewFailed(r),
                  })
                : ["application/pdf", "text/plain"].includes(mime)
                  ? h("iframe", { src: url, title: r.name + " preview" })
                  : mime === "video/mp4"
                    ? h("video", {
                        controls: true,
                        src: url,
                        onError: () => this.previewFailed(r),
                      })
                    : ["audio/mpeg", "audio/wav"].includes(mime)
                      ? h("audio", {
                          controls: true,
                          src: url,
                          onError: () => this.previewFailed(r),
                        })
                      : h(
                          "div",
                          null,
                          h(FileIcon, { r }),
                          h(
                            "p",
                            null,
                            "Preview is not available for this file type. Download the original.",
                          ),
                        ),
        ),
        h(
          "div",
          { className: "dialog-actions" },
          btn("Download", () => this.download(r), "primary", "download"),
        ),
      );
    }
    return h(
      "div",
      {
        className: "overlay",
        onMouseDown: (e) => {
          if (e.target === e.currentTarget && !this.state.busy)
            this.closeModal();
        },
      },
      h(
        "section",
        {
          className: "modal " + (m.type === "preview" ? "wide" : ""),
          role: "dialog",
          "aria-modal": true,
          "aria-labelledby": "dialog-title",
          ref: (el) => {
            this.modalRef.current = el;
          },
        },
        h(
          "div",
          { className: "modal-head" },
          h("h2", { id: "dialog-title" }, labels[m.type]),
          iconbtn("close", "Close dialog", () => this.closeModal(), {
            disabled: this.state.busy,
          }),
        ),
        content,
      ),
    );
  }
  loginView() {
    const s = this.state;
    if (s.registering) return this.registrationView();
    return h(
      "main",
      { className: "login-shell" },
      h(
        "div",
        { className: "login-left" },
        h(
          "div",
          { className: "brand" },
          h("img", { src: "/assets/logo.svg", alt: "" }),
          h("strong", null, "Unicloud"),
        ),
        h(
          "div",
          { className: "login-form" },
          h("span", { className: "eyebrow" }, "YOUR FILE WORKSPACE"),
          h("h1", null, "Welcome back"),
          h("p", null, "Sign in to access your files and manage your storage."),
          h(
            "div",
            { className: "role-tabs" },
            ["customer", "admin"].map((r) =>
              h(
                "button",
                {
                  key: r,
                  className: s.role === r ? "active" : "",
                  onClick: () => this.setState({ role: r, error: "" }),
                },
                I(r === "customer" ? "folder" : "lock"),
                r === "customer" ? "Customer" : "Administrator",
              ),
            ),
          ),
          h(
            "form",
            { onSubmit: (e) => this.login(e) },
            h(
              "label",
              null,
              "Email address",
              h("input", {
                type: "email",
                name: "email",
                placeholder: "Enter your email",
                required: true,
                autoComplete: "username",
              }),
            ),
            h(
              "label",
              null,
              "Password",
              h(
                "div",
                { className: "password-input" },
                h("input", {
                  type: s.showPassword ? "text" : "password",
                  name: "password",
                  placeholder: "Enter your password",
                  required: true,
                  autoComplete: "current-password",
                }),
                iconbtn(
                  "eye",
                  s.showPassword ? "Hide password" : "Show password",
                  () => this.setState({ showPassword: !s.showPassword }),
                ),
              ),
            ),
            s.error && h("p", { className: "error", role: "alert" }, s.error),
            h(
              "button",
              {
                className: "btn primary login-submit",
                type: "submit",
                disabled: s.busy,
              },
              s.busy ? "Signing in…" : "Sign in",
            ),
          ),
          s.notice &&
            h(
              "p",
              {
                className: s.noticeError ? "error" : "login-feedback",
                role: s.noticeError ? "alert" : "status",
              },
              s.notice,
            ),
          s.verificationUrl &&
            h(
              "a",
              {
                className: "btn primary local-verification-link",
                href: s.verificationUrl,
              },
              "Verify local account",
            ),
          btn(
            "Forgot password?",
            () =>
              this.setState({
                recovering: true,
                resetToken: "",
                recoveryCodeFlow: false,
                error: "",
                notice: "",
              }),
            "secondary",
            "lock",
          ),
          s.role === "customer" &&
            btn(
              "Create an account",
              () =>
                this.setState({
                  registering: true,
                  error: "",
                  notice: "",
                  verificationUrl: "",
                }),
              "secondary",
              "person",
            ),
          h(
            "p",
            { className: "login-foot" },
            I("lock", 14),
            s.role === "customer"
              ? "New accounts must verify their email before signing in."
              : "Administrator accounts are provisioned by the system owner.",
          ),
        ),
        h(
          "small",
          { className: "muted" },
          "Unicloud · Cloud storage management",
        ),
      ),
      h(
        "div",
        { className: "login-art" },
        h(
          "div",
          { className: "art-copy" },
          h("h2", null, "Your files, in one clear place."),
          h(
            "p",
            null,
            "Organize documents, find what you need, and share with confidence.",
          ),
        ),
        h(
          "div",
          { className: "art-orbit" },
          h("img", {
            src: "/assets/cloud-illustration.svg",
            alt: "Preview of the Unicloud file workspace, with folders, documents, and storage usage",
          }),
        ),
      ),
    );
  }
  publicView(p) {
    const suffix = this.state.shareGrant
      ? "?grant=" + encodeURIComponent(this.state.shareGrant)
      : "";
    const unlock = async (e) => {
      e.preventDefault();
      try {
        const result = await post("public/" + p.id + "/unlock", {
          password: new FormData(e.currentTarget).get("password"),
        });
        const data = await api(
          "public/" + p.id + "?grant=" + encodeURIComponent(result.grant),
        );
        this.setState({
          shareGrant: result.grant,
          sharePage: { ...data, id: p.id },
          error: "",
        });
      } catch (e) {
        this.setState({ error: e.message });
      }
    };
    return h(
      "main",
      { className: "public-shell" },
      h(
        "section",
        { className: "panel public-card" },
        h(
          "div",
          { className: "brand" },
          h("img", { src: "/assets/logo.svg", alt: "" }),
          h("strong", null, "Unicloud"),
        ),
        p.loading
          ? h("p", null, "Checking shared link...")
          : p.error
            ? h(
                "div",
                null,
                h("h1", null, "Link unavailable"),
                h("p", { className: "error" }, p.error),
                h(
                  "p",
                  null,
                  "For invited-account links, sign in and then reopen this link.",
                ),
              )
            : p.locked
              ? h(
                  "form",
                  { onSubmit: unlock },
                  h("h1", null, "Password-protected link"),
                  h(
                    "label",
                    null,
                    "Sharing password",
                    h("input", {
                      name: "password",
                      type: "password",
                      required: true,
                    }),
                  ),
                  this.state.error &&
                    h("p", { className: "error" }, this.state.error),
                  h(
                    "button",
                    { type: "submit", className: "btn primary" },
                    "Unlock link",
                  ),
                )
              : h(
                  "div",
                  null,
                  h("h1", null, p.name),
                  h("p", null, "Expires " + date(p.expires * 1000)),
                  (p.items || [])
                    .filter((r) => r.kind === "file")
                    .map((r) =>
                      h(
                        "div",
                        { className: "shared-preview-row", key: r.id },
                        h(
                          "div",
                          { className: "actions" },
                          h(FileIcon, { r }),
                          h("strong", null, r.relative_path || r.name),
                        ),
                        h(
                          "div",
                          { className: "actions" },
                          [
                            "image/png",
                            "image/jpeg",
                            "image/gif",
                            "image/webp",
                            "application/pdf",
                            "text/plain",
                            "video/mp4",
                            "audio/mpeg",
                            "audio/wav",
                          ].includes(r.mime) &&
                            h(
                              "a",
                              {
                                className: "btn secondary",
                                href:
                                  "/api/public/" +
                                  p.id +
                                  "/items/" +
                                  r.id +
                                  "/preview" +
                                  suffix,
                                target: "_blank",
                                rel: "noopener",
                              },
                              "Preview",
                            ),
                          p.download &&
                            h(
                              "a",
                              {
                                className: "btn primary",
                                href:
                                  "/api/public/" +
                                  p.id +
                                  "/items/" +
                                  r.id +
                                  "/download" +
                                  suffix,
                              },
                              "Download",
                            ),
                        ),
                      ),
                    ),
                ),
        btn("Go to sign in", () => this.nav("home"), "secondary"),
      ),
    );
  }
  render() {
    const s = this.state,
      d = s.data;
    if (s.sharePage) return this.publicView(s.sharePage);
    if (s.recovering) return this.recoveryView();
    if (s.loading)
      return h(
        "div",
        { className: "loading", role: "status", "aria-live": "polite" },
        h("img", { src: "/assets/logo.svg", alt: "" }),
        h("span", null, "Loading workspace…"),
      );
    if (s.startupError)
      return h(
        "main",
        { className: "public-shell" },
        h(
          "section",
          { className: "panel public-card" },
          h("h1", null, "Unable to load Unicloud"),
          h("p", { className: "error", role: "alert" }, s.startupError),
          btn(
            "Retry connection",
            () => {
              this.setState({ loading: true });
              this.refresh(true);
            },
            "primary",
            "refresh",
          ),
        ),
      );
    if (!d)
      return this.state.recovering ? this.recoveryView() : this.loginView();
    const admin = d.user.role === "admin";
    let page = s.page;
    if (
      admin &&
      ![
        "home",
        "users",
        "adminfiles",
        "storage",
        "adminshares",
        "activity",
        "notifications",
        "settings",
        "profile",
      ].includes(page)
    )
      page = "home";
    if (
      !admin &&
      ![
        "home",
        "drive",
        "shared",
        "trash",
        "storage",
        "activity",
        "notifications",
        "settings",
        "profile",
      ].includes(page)
    )
      page = "home";
    let body;
    if (page === "home") body = admin ? this.adminHome(d) : this.home(d);
    else if (page === "drive" || page === "trash")
      body = this.drive(d, page === "trash");
    else if (page === "shared" || page === "adminshares")
      body = this.shares(d, admin);
    else if (page === "storage") body = this.storage(d, admin);
    else if (page === "activity") body = this.activity(d);
    else if (page === "notifications") body = this.notifications(d);
    else if (page === "settings") body = this.settings(d);
    else if (page === "profile")
      body = admin ? this.legacySettings(d) : this.profile(d);
    else if (page === "users") body = this.users(d);
    else
      body = h(
        "div",
        { className: "page-inner" },
        h(
          "div",
          { className: "welcome" },
          h(
            "div",
            null,
            h("h1", null, "File metadata"),
            h(
              "p",
              null,
              "Private file contents are not available to administrators.",
            ),
          ),
        ),
        this.table(this.rows(d), true),
      );
    return h(
      "div",
      {
        className: "app-shell",
        onClick: (e) => {
          if (s.profileMenu && !e.target.closest(".profile-anchor"))
            this.setState({ profileMenu: false });
          if (s.menu && !e.target.closest(".menu-cell"))
            this.setState({ menu: null });
        },
      },
      h(
        "a",
        {
          className: "skip-link",
          href: "#main-content",
          onClick: (e) => {
            e.preventDefault();
            document.getElementById("main-content")?.focus();
          },
        },
        "Skip to main content",
      ),
      h("div", { inert: s.modal ? "" : undefined }, this.sidebar(d, admin)),
      s.mobileNav &&
        h("div", {
          className: "nav-overlay",
          onClick: () => this.setState({ mobileNav: false }),
        }),
      h(
        "div",
        {
          className: "workspace",
          inert: s.mobileNav || s.modal ? "" : undefined,
        },
        this.header(d, admin),
        h(
          "main",
          {
            className: "content",
            id: "main-content",
            tabIndex: -1,
            "aria-busy": s.busy,
          },
          s.connectionError &&
            h(
              "div",
              { className: "connection-banner", role: "alert" },
              h("span", null, s.connectionError),
              btn("Retry connection", () => this.refresh(), "secondary"),
            ),
          h(
            "div",
            { key: page + "-" + s.folder, className: "page-enter" },
            body,
          ),
        ),
        h("input", {
          id: "folder-upload",
          type: "file",
          multiple: true,
          webkitdirectory: "",
          hidden: true,
          onChange: (e) => {
            this.upload(e.target.files);
            e.target.value = "";
          },
        }),
        h("input", {
          id: "restore-backup",
          type: "file",
          accept: ".zip,application/zip",
          hidden: true,
          onChange: (e) => {
            if (e.target.files[0]) this.restoreBackup(e.target.files[0]);
            e.target.value = "";
          },
        }),
        h("input", {
          id: "file-upload",
          type: "file",
          multiple: true,
          ref: (el) => {
            this.fileInput.current = el;
          },
          hidden: true,
          onChange: (e) => {
            this.upload(e.target.files);
            e.target.value = "";
          },
        }),
      ),
      s.uploads.length > 0 &&
        h(
          "div",
          { className: "upload-queue" },
          h(
            "div",
            { className: "section-head" },
            h("strong", null, "Uploads"),
            s.busy
              ? btn(
                  "Cancel current",
                  () => this.uploadRequests.forEach((x) => x.abort()),
                  "secondary",
                )
              : iconbtn("close", "Close uploads", () =>
                  this.setState({ uploads: [] }),
                ),
          ),
          s.uploads.map((x) =>
            h(
              "div",
              { className: "upload-entry", key: x.id },
              h("strong", null, x.name),
              h("small", null, x.status),
              x.failed &&
                !s.busy &&
                btn(
                  "Retry / resume",
                  () => this.upload([x.file]),
                  "secondary",
                  "upload",
                ),
              h(
                "div",
                {
                  className: "mini-track",
                  role: "progressbar",
                  "aria-label": "Upload progress for " + x.name,
                  "aria-valuemin": 0,
                  "aria-valuemax": 100,
                  "aria-valuenow": x.progress,
                },
                h("i", { style: { width: x.progress + "%" } }),
              ),
            ),
          ),
        ),
      this.modal(d),
      s.notice &&
        h(
          "div",
          {
            className: "toast " + (s.noticeError ? "toast-error" : ""),
            role: s.noticeError ? "alert" : "status",
            "aria-live": s.noticeError ? "assertive" : "polite",
          },
          I(s.noticeError ? "close" : "check"),
          s.notice,
        ),
    );
  }
}
const root = document.getElementById("root");
if (ReactDOM.createRoot) ReactDOM.createRoot(root).render(h(App));
else ReactDOM.render(h(App), root);
