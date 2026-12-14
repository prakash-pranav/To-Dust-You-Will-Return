#!/usr/bin/python3
# coding=utf-8
"""
main.py — Pygbag WebAssembly & Desktop Entry Point for "TO DUST YOU WILL RETURN — Demo"
"""
import asyncio
import sys
import traceback
import pygame

WIDTH, HEIGHT = 800, 560


async def _show_fatal_error(err_text):
    try:
        screen = pygame.display.get_surface() or pygame.display.set_mode((WIDTH, HEIGHT))
        font = pygame.font.Font(None, 20)
        lines = err_text.splitlines()[-22:]
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return
            screen.fill((28, 12, 14))
            screen.blit(font.render("TO DUST YOU WILL RETURN — STARTUP ERROR:", True, (255, 220, 80)), (16, 14))
            y = 44
            for ln in lines:
                screen.blit(font.render(ln[:92], True, (255, 240, 230)), (16, y))
                y += 22
            pygame.display.flip()
            await asyncio.sleep(0.05)
    except Exception:
        pass


async def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    screen.fill((18, 14, 12))
    try:
        f = pygame.font.Font(None, 28)
        t = f.render("TO DUST YOU WILL RETURN — Booting...", True, (252, 218, 108))
        screen.blit(t, (WIDTH // 2 - t.get_width() // 2, HEIGHT // 2 - 14))
    except Exception:
        pass
    pygame.display.flip()
    await asyncio.sleep(0)

    try:
        from to_dust_you_will_return import LadderHumusRPG
        game = LadderHumusRPG(defer_init=True)
        await asyncio.sleep(0)
        await game.init_async()
        await game.run_async()
    except Exception:
        tb = traceback.format_exc()
        print(tb, file=sys.stderr)
        await _show_fatal_error(tb)


asyncio.run(main())
