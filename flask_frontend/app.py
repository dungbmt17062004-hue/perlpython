from pathlib import Path

from flask import Flask, render_template, send_from_directory


BASE_DIR = Path(__file__).resolve().parent

# Thư mục build frontend (Vite) hiện được đặt TRỰC TIẾP trong flask_frontend/dist
# -> Không còn phụ thuộc vào folder `frontend/` hay `../dist` bên ngoài.
# - dist/index.html: file HTML gốc
# - dist/assets/: bundle JS/CSS đã build
DIST_DIR = (BASE_DIR / "dist").resolve()
ASSETS_DIR = DIST_DIR / "assets"


def create_app() -> Flask:
    """
    Khởi tạo Flask app để serve UI React đã build sẵn
    mà KHÔNG thay đổi code/logic trong folder frontend.
    """
    app = Flask(
        __name__,
        static_folder=str(ASSETS_DIR),
        template_folder=str(DIST_DIR),
    )

    @app.route("/")
    def index():
        """
        Trả về trang HTML chính của frontend (build từ Vite).
        """
        return render_template("index.html")

    @app.route("/assets/<path:filename>")
    def assets(filename: str):
        """
        Serve các file tĩnh được build bởi Vite (JS/CSS, v.v.).
        Đường dẫn này khớp với tag <script src="/assets/..."> trong dist/index.html.
        """
        return send_from_directory(app.static_folder, filename)

    @app.route("/<path:path>")
    def catch_all(path):
        """
        Catch-all route để hỗ trợ SPA routing (React Router).
        Nếu không khớp với các route API hoặc static file ở trên,
        trả về index.html để frontend tự xử lý routing.
        """
        return render_template("index.html")

    @app.route("/healthz")
    def healthz():
        """
        Endpoint đơn giản để kiểm tra Flask frontend sống.
        """
        return {"status": "ok"}

    return app


app = create_app()


if __name__ == "__main__":
    # Chạy Flask dev server cho frontend
    # Lưu ý: API backend FastAPI/Django/... vẫn chạy riêng tại /api/*
    app.run(host="0.0.0.0", port=5000, debug=True)


