import flet as ft

from flet_stacked import RouteChangeEvent, Stacked

PACKAGES = {
    "flet": {
        "version": "1.1.0",
        "desc": "Build multi-platform apps in pure Python. No frontend experience required.",
        "downloads": "1.2M",
        "color": ft.Colors.BLUE,
        "icon": ft.Icons.WIDGETS,
    },
    "numpy": {
        "version": "2.1.3",
        "desc": "The fundamental package for scientific computing with Python.",
        "downloads": "52M",
        "color": ft.Colors.GREEN,
        "icon": ft.Icons.GRID_ON,
    },
    "requests": {
        "version": "2.32.3",
        "desc": "HTTP library for humans. Simple, readable, batteries included.",
        "downloads": "210M",
        "color": ft.Colors.PURPLE,
        "icon": ft.Icons.CLOUD_DOWNLOAD,
    },
    "pydantic": {
        "version": "2.10.0",
        "desc": "Data validation using Python type hints. Fast and extensible.",
        "downloads": "85M",
        "color": ft.Colors.PINK,
        "icon": ft.Icons.VERIFIED,
    },
    "rich": {
        "version": "13.9.4",
        "desc": "Rich text, tables, progress bars and tracebacks in the terminal.",
        "downloads": "34M",
        "color": ft.Colors.ORANGE,
        "icon": ft.Icons.TEXT_FORMAT,
    },
    "fastapi": {
        "version": "0.115.5",
        "desc": "High-performance async web framework with automatic OpenAPI.",
        "downloads": "41M",
        "color": ft.Colors.TEAL,
        "icon": ft.Icons.BOLT,
    },
}


def main(page: ft.Page):
    page.title = "Package cards · flet-stacked"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.window.width = 1020
    page.window.height = 760

    state = {"slug": None}

    # ---------- header (breadcrumb driven by events) ----------
    header_title = ft.Text("Packages", size=14, weight=ft.FontWeight.BOLD)

    def refresh_header():
        header_title.value = (
            f"Packages › {state['slug']}" if state["slug"] else "Packages"
        )
        page.update()

    def on_change(event: RouteChangeEvent):
        state["slug"] = event.params.get("slug") if event.to_route == "detail" else None
        refresh_header()

    # ---------- card component ----------
    def package_card(slug: str, info: dict) -> ft.Control:
        def open_detail(e):
            async def _go():
                await stacked.switch_async("detail", params={"slug": slug}, force=True)

            page.run_task(_go)

        return ft.Container(
            width=300,
            height=190,
            padding=16,
            border_radius=14,
            bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.WHITE),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
            ink=True,
            on_click=open_detail,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                width=44,
                                height=44,
                                border_radius=10,
                                bgcolor=ft.Colors.with_opacity(0.18, info["color"]),
                                alignment=ft.Alignment(0, 0),
                                content=ft.Icon(
                                    info["icon"], color=info["color"], size=22
                                ),
                            ),
                            ft.Column(
                                [
                                    ft.Text(slug, size=16, weight=ft.FontWeight.BOLD),
                                    ft.Text(
                                        f"v{info['version']}",
                                        size=11,
                                        color=ft.Colors.GREY_400,
                                    ),
                                ],
                                spacing=0,
                                expand=True,
                            ),
                            ft.Icon(
                                ft.Icons.OPEN_IN_NEW,
                                size=14,
                                color=ft.Colors.GREY_500,
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Container(height=12),
                    ft.Text(
                        info["desc"],
                        size=12,
                        color=ft.Colors.GREY_300,
                        max_lines=3,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Container(expand=True),
                    ft.Row(
                        [
                            ft.Icon(
                                ft.Icons.CLOUD_DOWNLOAD,
                                size=12,
                                color=ft.Colors.GREY_500,
                            ),
                            ft.Text(
                                f"{info['downloads']} / month",
                                size=11,
                                color=ft.Colors.GREY_400,
                            ),
                        ],
                        spacing=4,
                    ),
                ],
                spacing=0,
            ),
        )

    # ---------- routes ----------
    def grid_page():
        return ft.Column(
            [
                ft.Text("Browse packages", size=30, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Click a card — the forward transition plays.",
                    size=13,
                    color=ft.Colors.GREY_400,
                ),
                ft.Container(height=20),
                ft.Row(
                    [package_card(slug, info) for slug, info in PACKAGES.items()],
                    wrap=True,
                    spacing=16,
                    run_spacing=16,
                ),
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def detail_page(slug: str = "", **_):
        info = PACKAGES.get(slug, PACKAGES["flet"])

        def go_back(e):
            async def _run():
                if stacked.can_go_back():
                    await stacked.go_back_async()
                else:
                    await stacked.switch_async("grid")

            page.run_task(_run)

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.IconButton(
                            ft.Icons.ARROW_BACK,
                            tooltip="Back to grid",
                            on_click=go_back,
                        ),
                        ft.Container(
                            width=64,
                            height=64,
                            border_radius=14,
                            bgcolor=ft.Colors.with_opacity(0.18, info["color"]),
                            alignment=ft.Alignment(0, 0),
                            content=ft.Icon(info["icon"], color=info["color"], size=32),
                        ),
                        ft.Column(
                            [
                                ft.Text(slug, size=32, weight=ft.FontWeight.BOLD),
                                ft.Text(
                                    f"v{info['version']}  ·  {info['downloads']} downloads / month",
                                    size=12,
                                    color=ft.Colors.GREY_400,
                                ),
                            ],
                            spacing=2,
                        ),
                    ],
                    spacing=16,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=28),
                ft.Text(info["desc"], size=15, color=ft.Colors.GREY_300),
                ft.Container(height=28),
                ft.Row(
                    [
                        ft.Button(
                            "Install",
                            icon=ft.Icons.DOWNLOAD,
                            style=ft.ButtonStyle(
                                bgcolor=info["color"],
                                color=ft.Colors.BLACK,
                            ),
                        ),
                        ft.OutlinedButton("View source", icon=ft.Icons.CODE),
                        ft.OutlinedButton("Changelog", icon=ft.Icons.LIST_ALT),
                    ],
                    spacing=12,
                ),
                ft.Container(height=36),
                ft.Divider(),
                ft.Container(height=16),
                ft.Row(
                    [
                        _stat("Version", info["version"]),
                        _stat("Downloads", info["downloads"]),
                        _stat("License", "MIT"),
                        _stat("Python", "≥ 3.9"),
                    ],
                    spacing=24,
                ),
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def _stat(label: str, value: str):
        return ft.Column(
            [
                ft.Text(label, size=11, color=ft.Colors.GREY_500),
                ft.Text(value, size=16, weight=ft.FontWeight.W_600),
            ],
            spacing=2,
        )

    # ---------- Stacked ----------
    stacked = Stacked(
        {"grid": grid_page, "detail": detail_page},
        index="grid",
        on_route_change=on_change,
        forward_transition=ft.AnimatedSwitcherTransition.SCALE,
        backward_transition=ft.AnimatedSwitcherTransition.FADE,
        duration=280,
        reverse_duration=200,
    )

    # ---------- layout ----------
    page.add(
        ft.Container(
            padding=ft.Padding.symmetric(horizontal=20, vertical=12),
            bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.WHITE),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.INVENTORY_2, size=18),
                    header_title,
                ],
                spacing=10,
            ),
        ),
        ft.Divider(height=1),
        ft.Container(padding=28, expand=True, content=stacked),
    )

    refresh_header()


if __name__ == "__main__":
    ft.run(main)
