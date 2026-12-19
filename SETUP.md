# Локальная настройка RobloxMall

Рабочий репозиторий расположен в `C:\Users\lonel\Desktop\RobloxMall`. Открывай этот каталог в Codex. Windows x64, сборка 26300. Версии и проверки перечислены в [TOOLS.md](TOOLS.md).

1. Открой в Roblox Studio `tests/MallSetup.rbxlx`. Это тестовая сцена. Плагин Rojo уже установлен в `%LOCALAPPDATA%\Roblox\Plugins\Rojo.rbxm`.
2. В PowerShell из корня проекта запусти `./tools/Start-Rojo.ps1 -Test`. В Studio выбери тестовое место и нажми Connect для `localhost:34872`. После проверки останови сервер Ctrl+C.
3. Запусти `./tools/Check-Code.ps1` для StyLua, Selene и Luau LSP. `./tools/Build-Prop.ps1` пересоздаёт Blender-исходник, экспорты и PNG.
4. MCP Studio уже доступен локальному Codex. После смены версии Studio проверь `codex mcp list` и список открытых мест. При необходимости используй Assistant → Manage MCP Servers → Enable Studio as MCP server → Quick connect для Codex.
5. Если переносишь проект, распакуй архивы из [реестра релизов](docs/releases.txt) в `tools/bin`, размести файл определений Luau там же под именем `roblox-globalTypes.d.luau` и скопируй Rojo.rbxm в каталог плагинов Studio. Сверь SHA-256 перед использованием.

Резервная копия исходного `config.toml` и пользовательского PATH сохранена в `C:\Users\lonel\Documents\Codex\2026-12-19\new-chat-5\work\backup`. Глобальный PATH и настройки MCP сохранили исходные значения. Инструменты проекта запускаются из `tools/bin`.

[Roblox AI и MCP](https://create.roblox.com/docs/ai/accelerated-workflows) · [Codex MCP](https://developers.openai.com/codex/mcp/)
