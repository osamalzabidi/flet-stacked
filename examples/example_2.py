import asyncio

import flet as ft

from flet_stacked import RouteChangeEvent, Stacked


def main(page: ft.Page):
    page.title = "flet-stacked · advanced demo"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.window.width = 1150
    page.window.height = 740

    editor_ref: dict = {"field": None, "dirty": False}
    log_view = ft.ListView(spacing=2, auto_scroll=True, expand=True)

    def log(msg: str, color=ft.Colors.GREY_400):
        log_view.controls.append(
            ft.Text(msg, size=11, font_family="monospace", color=color)
        )
        page.update()

    # ---------- route factories ----------
    def dashboard_page():
        return ft.Column(
            [
                ft.Text("Dashboard", size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Overview metrics go here.", color=ft.Colors.GREY_400),
            ],
            expand=True,
        )

    def user_page(user_id: int = 0, **_):
        return ft.Column(
            [
                ft.Text(f"User #{user_id}", size=28, weight=ft.FontWeight.BOLD),
                ft.Text(
                    f"Profile payload for user {user_id} would stream in here.",
                    color=ft.Colors.GREY_400,
                ),
            ],
            expand=True,
        )

    def editor_page():
        field = ft.TextField(
            label="Scratch pad",
            multiline=True,
            min_lines=8,
            on_change=lambda e: editor_ref.__setitem__("dirty", True),
        )
        editor_ref["field"] = field

        def save(_):
            editor_ref["dirty"] = False
            log("editor saved", color=ft.Colors.GREEN_300)

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("Editor", size=28, weight=ft.FontWeight.BOLD),
                        ft.Button("Save", on_click=save),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Text(
                    "Type anything, then navigate — the guard fires.",
                    color=ft.Colors.GREY_400,
                ),
                ft.Container(height=8),
                field,
            ],
            expand=True,
        )

    def settings_page():
        return ft.Column(
            [
                ft.Text("Settings", size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Preferences go here.", color=ft.Colors.GREY_400),
            ],
            expand=True,
        )

    # ---------- async guard ----------
    async def confirm_discard() -> bool:
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[bool] = loop.create_future()

        def close(result: bool):
            if not fut.done():
                fut.set_result(result)
            page.pop_dialog()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Discard changes?"),
            content=ft.Text("You have unsaved edits in the editor."),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: close(False)),
                ft.TextButton("Discard", on_click=lambda e: close(True)),
            ],
        )
        page.show_dialog(dlg)
        return await fut

    async def guard(from_route: str, to_route: str) -> bool:
        if from_route == "editor" and editor_ref["dirty"]:
            ok = await confirm_discard()
            if ok:
                editor_ref["dirty"] = False
                if editor_ref["field"] is not None:
                    editor_ref["field"].value = ""
                return True
            return False
        return True

    # ---------- toolbar refs ----------
    breadcrumb = ft.Text("", size=13, color=ft.Colors.GREY_400)
    back_btn = ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back (history)")
    fwd_btn = ft.IconButton(ft.Icons.ARROW_FORWARD, tooltip="Forward (history)")
    prev_btn = ft.IconButton(ft.Icons.KEYBOARD_ARROW_LEFT, tooltip="Previous route")
    next_btn = ft.IconButton(ft.Icons.KEYBOARD_ARROW_RIGHT, tooltip="Next route")

    def refresh_toolbar():
        back_btn.disabled = not stacked.can_go_back()
        fwd_btn.disabled = not stacked.can_go_forward()
        prev_btn.disabled = not stacked.can_go_prev()
        next_btn.disabled = not stacked.can_go_next()
        breadcrumb.value = " › ".join(
            list(stacked.history()) + [stacked.current_route()]
        )
        page.update()

    def on_change(event: RouteChangeEvent):
        log(str(event), color=ft.Colors.CYAN_200)
        refresh_toolbar()

    # ---------- Stacked ----------
    stacked = Stacked(
        {
            "dashboard": dashboard_page,
            "users": user_page,
            "editor": editor_page,
            "settings": settings_page,
        },
        index="dashboard",
        on_route_change=on_change,
        on_before_leave=guard,
        max_history=30,
        forward_transition=ft.AnimatedSwitcherTransition.SCALE,
        backward_transition=ft.AnimatedSwitcherTransition.FADE,
        duration=220,
    )

    # ⬇️ The only change: sync handlers → page.run_task(<async variant>)
    back_btn.on_click = lambda e: page.run_task(stacked.go_back_async)
    fwd_btn.on_click = lambda e: page.run_task(stacked.go_forward_async)
    prev_btn.on_click = lambda e: page.run_task(stacked.go_prev_async)
    next_btn.on_click = lambda e: page.run_task(stacked.go_next_async)

    # ---------- navigation helpers ----------
    def nav_to(route: str):
        page.run_task(stacked.switch_async, route)

    def open_user(uid: int):
        async def _go():
            await stacked.switch_async("users", params={"user_id": uid}, force=True)

        page.run_task(_go)

    def nav_item(route: str, label: str):
        return ft.Container(
            content=ft.Row(
                [ft.Icon(ft.Icons.CIRCLE, size=6), ft.Text(label, size=14)],
                spacing=8,
            ),
            padding=ft.Padding.symmetric(vertical=6, horizontal=8),
            border_radius=6,
            on_click=lambda e, r=route: nav_to(r),
        )

    # ---------- layout ----------
    sidebar = ft.Container(
        width=220,
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.WHITE),
        padding=16,
        content=ft.Column(
            [
                ft.Text("flet-stacked", size=18, weight=ft.FontWeight.BOLD),
                ft.Text("Advanced demo", size=11, color=ft.Colors.GREY_500),
                ft.Divider(),
                nav_item("dashboard", "Dashboard"),
                nav_item("users", "Users"),
                nav_item("editor", "Editor (guarded)"),
                nav_item("settings", "Settings"),
                ft.Divider(),
                ft.Text("Open user", size=11, color=ft.Colors.GREY_500),
                ft.Row(
                    [
                        ft.Button("1", on_click=lambda e: open_user(1)),
                        ft.Button("7", on_click=lambda e: open_user(7)),
                        ft.Button("42", on_click=lambda e: open_user(42)),
                    ],
                    wrap=True,
                ),
            ],
            spacing=4,
        ),
    )

    main_area = ft.Column(
        [
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=6),
                content=ft.Row(
                    [
                        back_btn,
                        fwd_btn,
                        ft.VerticalDivider(),
                        prev_btn,
                        next_btn,
                        ft.Container(width=12),
                        breadcrumb,
                    ],
                    spacing=4,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ),
            ft.Divider(height=1),
            ft.Container(padding=24, expand=True, content=stacked),
        ],
        expand=True,
        spacing=0,
    )

    log_panel = ft.Container(
        width=320,
        padding=12,
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.WHITE),
        content=ft.Column(
            [
                ft.Text("Route events", size=12, weight=ft.FontWeight.BOLD),
                ft.Divider(height=1),
                log_view,
            ],
            expand=True,
            spacing=6,
        ),
    )

    page.add(
        ft.Row(
            [
                sidebar,
                ft.VerticalDivider(width=1),
                main_area,
                ft.VerticalDivider(width=1),
                log_panel,
            ],
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
    )

    refresh_toolbar()
    log(f"ready · initial={stacked.current_route()}", color=ft.Colors.GREEN_300)


if __name__ == "__main__":
    ft.run(main)
