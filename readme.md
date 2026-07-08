# AudioPing

AudioPing is an NVDA add-on that keeps audio output active to prevent speech clipping on devices with aggressive power saving.

Some USB headsets, Bluetooth devices, monitors, docking stations, and external audio interfaces turn off their audio path shortly after silence. When NVDA starts speaking again, the first milliseconds of speech can be lost. AudioPing reduces this problem by sending a very quiet periodic signal through NVDA's normal audio output path.

## Features

- Starts automatically with NVDA.
- Plays a practically inaudible low-level periodic signal.
- Does not change the synthesizer, voice, volume, or speech settings.
- Uses NVDA's standard configuration system.
- Stops automatically when NVDA exits or the add-on is disabled.
- Uses NVDA's built-in audio support; no third-party Python packages are required.

## Settings

Open **NVDA menu > Preferences > Settings > AudioPing**.

Available options:

- **Enable AudioPing**: turns the background ping on or off.
- **Signal level**: choose between **Very quiet** and **Quiet**.
- **Ping interval**: choose how often AudioPing refreshes the audio output.

The default settings are intended to be conservative: enabled, very quiet level, and a 500 ms interval.

## How it works

AudioPing creates a background worker that opens an NVDA `nvwave.WavePlayer` stream. The worker periodically feeds a short, very low-amplitude PCM buffer. The signal is designed to keep the audio device awake while avoiding noticeable CPU usage or audible output.

If the audio device cannot be opened, AudioPing logs the error and stops its worker instead of blocking NVDA.

# AudioPing — Русское описание

AudioPing — дополнение NVDA, которое удерживает аудиовыход активным и помогает избежать обрезания начала речи на устройствах с агрессивным энергосбережением.

Некоторые USB-наушники, Bluetooth-устройства, мониторы, док-станции и внешние аудиоинтерфейсы отключают аудиотракт после короткой тишины. Когда NVDA снова начинает говорить, первые миллисекунды фразы могут пропасть. AudioPing уменьшает эту проблему, периодически отправляя очень тихий сигнал через обычный аудиовыход NVDA.

## Возможности

- Автоматически запускается вместе с NVDA.
- Воспроизводит практически неслышимый тихий периодический сигнал.
- Не меняет синтезатор речи, голос, громкость и параметры речи.
- Сохраняет настройки стандартным способом NVDA.
- Автоматически останавливается при выходе из NVDA или отключении дополнения.
- Использует встроенную аудиоподсистему NVDA; сторонние Python-пакеты не нужны.

## Настройки

Откройте **Меню NVDA > Параметры > Настройки > AudioPing**.

Доступные параметры:

- **Включить AudioPing**: включает или выключает фоновый сигнал.
- **Уровень сигнала**: выбор между **Очень тихо** и **Тихо**.
- **Интервал сигнала**: как часто AudioPing обновляет аудиовыход.

По умолчанию используются осторожные значения: включено, очень тихий уровень и интервал 500 мс.
