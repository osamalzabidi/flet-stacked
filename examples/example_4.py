import asyncio
import math
from typing import cast

import flet as ft

from flet_stacked import Stacked

VISA_GRADIENT = ft.LinearGradient(
    begin=ft.Alignment(-1, -1),
    end=ft.Alignment(1, 1),
    colors=["#1A1F71", "#3355D4", "#5B7FEF"],
)

MC_GRADIENT = ft.LinearGradient(
    begin=ft.Alignment(-1, -1),
    end=ft.Alignment(1, 1),
    colors=["#1A0F2B", "#C13584", "#EB001B", "#F79E1B"],
)

AMEX_GRADIENT = ft.LinearGradient(
    begin=ft.Alignment(-1, -1),
    end=ft.Alignment(1, 1),
    colors=["#006FCF", "#00AEEF", "#5BC5F2"],
)


class FlipCard(ft.Container):
    """Card that flips between its front and back face when tapped."""

    def __init__(self, front: ft.Control, back: ft.Control, **kwargs):
        self._stacked = Stacked(
            {"front": front, "back": back},
            index="front",
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=0,
            reverse_duration=0,
        )
        super().__init__(
            width=340,
            height=210,
            border_radius=18,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=ft.BoxShadow(
                blur_radius=26,
                spread_radius=-6,
                color=ft.Colors.with_opacity(0.55, ft.Colors.BLACK),
                offset=ft.Offset(0, 12),
            ),
            animate_rotation=ft.Animation(220, ft.AnimationCurve.EASE_IN_OUT),
            rotate=ft.Rotate(angle=0),
            on_click=self._flip,
            content=self._stacked,
            **kwargs,
        )
        self._flipping = False

    @property
    def side(self) -> str:
        return self._stacked.current_route()

    async def _flip(self, e):
        if self._flipping:
            return
        self._flipping = True
        try:
            # Turn edge-on (front disappears)
            self.rotate = ft.Rotate(angle=math.pi / 2)
            self.update()
            await asyncio.sleep(0.24)

            # Swap the face while nothing is visible
            await self._stacked.switch_async(
                "back" if self.side == "front" else "front"
            )

            # Rotate the other face into view
            self.rotate = ft.Rotate(angle=0)
            self.update()
            await asyncio.sleep(0.24)
        finally:
            self._flipping = False


# ---------- shared card widgets ----------
def _chip() -> ft.Control:
    return ft.Container(
        width=46,
        height=34,
        border_radius=6,
        bgcolor=ft.Colors.with_opacity(0.95, ft.Colors.AMBER_200),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.6, ft.Colors.AMBER_800)),
        content=ft.Stack(
            [
                ft.Container(
                    width=14,
                    height=34,
                    left=16,
                    bgcolor=ft.Colors.with_opacity(0.25, ft.Colors.AMBER_800),
                ),
                ft.Container(
                    width=46,
                    height=10,
                    top=12,
                    bgcolor=ft.Colors.with_opacity(0.25, ft.Colors.AMBER_800),
                ),
            ],
        ),
    )


def _brand(brand: str) -> ft.Control:
    if brand == "visa":
        return ft.Text(
            "VISA",
            size=22,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.WHITE,
            italic=True,
        )
    if brand == "mastercard":
        return ft.Row(
            [
                ft.Container(
                    width=22,
                    height=22,
                    border_radius=11,
                    bgcolor=ft.Colors.with_opacity(0.9, ft.Colors.RED_500),
                ),
                ft.Container(
                    width=22,
                    height=22,
                    border_radius=11,
                    bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.ORANGE_400),
                    margin=ft.Margin.only(left=-10),
                ),
            ],
            spacing=0,
        )
    return ft.Text(
        "AMEX",
        size=20,
        weight=ft.FontWeight.BOLD,
        color=ft.Colors.WHITE,
        italic=True,
    )


def _front(
    *,
    brand: str,
    number: str,
    holder: str,
    expiry: str,
    gradient: ft.LinearGradient,
) -> ft.Control:
    return ft.Container(
        expand=True,
        gradient=gradient,
        padding=22,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(
                            "DEBIT",
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE),
                        ),
                        ft.Container(expand=True),
                        _brand(brand),
                    ],
                ),
                ft.Container(expand=True),
                _chip(),
                ft.Container(height=14),
                ft.Text(
                    number,
                    size=19,
                    font_family="monospace",
                    weight=ft.FontWeight.W_500,
                    color=ft.Colors.WHITE,
                ),
                ft.Container(expand=True),
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    "CARD HOLDER",
                                    size=8,
                                    color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
                                ),
                                ft.Text(holder.upper(), size=12, color=ft.Colors.WHITE),
                            ],
                            spacing=1,
                        ),
                        ft.Container(width=32),
                        ft.Column(
                            [
                                ft.Text(
                                    "EXPIRES",
                                    size=8,
                                    color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
                                ),
                                ft.Text(expiry, size=12, color=ft.Colors.WHITE),
                            ],
                            spacing=1,
                        ),
                        ft.Container(expand=True),
                        ft.Row(
                            [
                                ft.Icon(
                                    ft.Icons.AUTORENEW,
                                    size=11,
                                    color=ft.Colors.with_opacity(0.55, ft.Colors.WHITE),
                                ),
                                ft.Text(
                                    "tap to flip",
                                    size=9,
                                    color=ft.Colors.with_opacity(0.55, ft.Colors.WHITE),
                                ),
                            ],
                            spacing=4,
                        ),
                    ],
                ),
            ],
        ),
    )


def _back(*, brand: str, cvv: str, gradient: ft.LinearGradient) -> ft.Control:
    return ft.Container(
        expand=True,
        gradient=gradient,
        content=ft.Column(
            [
                ft.Container(height=38, bgcolor="#111111"),
                ft.Container(height=10),
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=22),
                    content=ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Container(
                                        expand=True,
                                        height=34,
                                        bgcolor=ft.Colors.with_opacity(
                                            0.95, ft.Colors.GREY_200
                                        ),
                                        border_radius=4,
                                        padding=ft.Padding.symmetric(
                                            horizontal=10, vertical=8
                                        ),
                                        content=ft.Text(
                                            "Authorized signature — not valid unless signed",
                                            size=8,
                                            italic=True,
                                            color=ft.Colors.GREY_800,
                                        ),
                                    ),
                                    ft.Container(width=10),
                                    ft.Container(
                                        width=62,
                                        height=34,
                                        bgcolor=ft.Colors.WHITE,
                                        border_radius=4,
                                        alignment=ft.Alignment(0, 0),
                                        content=ft.Text(
                                            cvv,
                                            size=14,
                                            font_family="monospace",
                                            weight=ft.FontWeight.BOLD,
                                            color=ft.Colors.BLACK,
                                        ),
                                    ),
                                ],
                            ),
                            ft.Container(height=6),
                            ft.Row(
                                [
                                    ft.Container(expand=True),
                                    ft.Text(
                                        "CVV",
                                        size=8,
                                        color=ft.Colors.with_opacity(
                                            0.8, ft.Colors.WHITE
                                        ),
                                    ),
                                    ft.Container(width=52),
                                ],
                            ),
                        ],
                    ),
                ),
                ft.Container(expand=True),
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=22, vertical=14),
                    content=ft.Row(
                        [
                            ft.Text(
                                f"{brand.upper()} · Issued by Flet Bank",
                                size=9,
                                color=ft.Colors.with_opacity(0.75, ft.Colors.WHITE),
                            ),
                            ft.Container(expand=True),
                            _brand(brand),
                        ],
                    ),
                ),
            ],
            spacing=0,
        ),
    )


def main(page: ft.Page):
    page.title = "Flip cards · flet-stacked"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.window.width = 900
    page.window.height = 780
    page.bgcolor = ft.Colors.GREY_900

    cards = [
        FlipCard(
            _front(
                brand="visa",
                number="•••• •••• •••• 4242",
                holder="Osama M.",
                expiry="09/28",
                gradient=VISA_GRADIENT,
            ),
            _back(brand="visa", cvv="912", gradient=VISA_GRADIENT),
        ),
        FlipCard(
            _front(
                brand="mastercard",
                number="•••• •••• •••• 8317",
                holder="Osama M.",
                expiry="12/27",
                gradient=MC_GRADIENT,
            ),
            _back(brand="mastercard", cvv="445", gradient=MC_GRADIENT),
        ),
        FlipCard(
            _front(
                brand="amex",
                number="•••• •••••• •••42",
                holder="Osama M.",
                expiry="03/29",
                gradient=AMEX_GRADIENT,
            ),
            _back(brand="amex", cvv="7001", gradient=AMEX_GRADIENT),
        ),
    ]

    page.add(
        ft.Container(
            padding=28,
            content=ft.Column(
                controls=cast(
                    list[ft.Control],
                    [
                        ft.Text("Wallet", size=32, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            "Tap a card to flip it over.",
                            size=13,
                            color=ft.Colors.GREY_400,
                        ),
                        ft.Container(height=20),
                        ft.Row(
                            controls=cast(list[ft.Control], cards),
                            wrap=True,
                            spacing=28,
                            run_spacing=28,
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                    ],
                ),
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ),
    )


if __name__ == "__main__":
    ft.run(main)
