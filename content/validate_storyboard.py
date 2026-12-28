"""Validate storyboard metadata before image generation. No external dependencies."""
import argparse
import json
from pathlib import Path

FIELDS = ('location', 'shot_size', 'camera_angle', 'camera_height', 'pose', 'action')
REQUIRED = ('character', 'story_role', 'file', 'emotion', *FIELDS)
ROLES = {'identity', 'style', 'composition'}
BACKGROUND_MOTION = {'steam', 'blink', 'blinking', 'clouds', 'пар', 'моргание'}

def normalized(value):
    return ' '.join(value.casefold().split())

def differences(a, b):
    return sum(normalized(a[k]) != normalized(b[k]) for k in FIELDS)

def deliberate(scene):
    return scene.get('intentional_repeat') is True and isinstance(scene.get('repeat_reason'), str) and bool(scene['repeat_reason'].strip())

def validate(data, history=None, assets_root=None):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ['Корень JSON должен быть объектом'], warnings
    if not isinstance(data.get('episode_id'), str) or not data['episode_id'].strip():
        errors.append('Требуется episode_id')
    scenes = data.get('scenes')
    if not isinstance(scenes, list) or not scenes:
        return errors + ['Требуется непустой массив scenes'], warnings
    if 'ending' in data:
        ending = data['ending']
        if not isinstance(ending, dict) or not all(
                isinstance(ending.get(key), str) and ending[key].strip()
                for key in ('reward', 'reaction')):
            errors.append('Финал: заполните предмет радости и реакцию Бориса в ending')
        if isinstance(scenes[-1], dict) and scenes[-1].get('character') != 'boris':
            errors.append('Финал: последний сюжетный план должен показывать Бориса')
    elif data.get('motion_profile') == 'story':
        warnings.append('Для нового выпуска укажите в ending, чему и как радуется Борис')
    valid = []
    ids, files = set(), set()
    for pos, scene in enumerate(scenes, 1):
        prefix = f'Сцена {pos}'
        before = len(errors)
        if not isinstance(scene, dict):
            errors.append(f'{prefix}: ожидается объект')
            continue
        if type(scene.get('id')) is not int or scene['id'] <= 0 or scene['id'] in ids:
            errors.append(f'{prefix}: нужен уникальный положительный целочисленный id')
        else:
            ids.add(scene['id'])
        for key in REQUIRED:
            if not isinstance(scene.get(key), str) or not scene[key].strip():
                errors.append(f'{prefix}: заполнить {key}')
        if isinstance(scene.get('file'), str):
            if scene['file'] in files:
                errors.append(f'{prefix}: повторяется file')
            files.add(scene['file'])
        if type(scene.get('frames')) is not int or scene['frames'] <= 0:
            errors.append(f'{prefix}: frames должно быть положительным целым')
        if type(scene.get('intentional_repeat', False)) is not bool:
            errors.append(f'{prefix}: intentional_repeat должно быть boolean')
        if scene.get('intentional_repeat') and not deliberate(scene):
            errors.append(f'{prefix}: объяснить намеренный повтор в repeat_reason')
        if 'surface' in scene or 'refreshments' in scene:
            surface = scene.get('surface')
            if not isinstance(surface, str) or not surface.strip() or type(scene.get('refreshments')) is not bool:
                errors.append(f'{prefix}: укажите surface и логическое значение refreshments')
            elif scene['refreshments'] and surface != 'boris_desk':
                errors.append(f'{prefix}: еда и посуда допустимы только на личном столе Бориса')
        motion = scene.get('motion')
        if not isinstance(motion, list) or not all(isinstance(x, str) and x.strip() for x in motion):
            errors.append(f'{prefix}: motion должен быть массивом названий движений')
        elif data.get('motion_profile') == 'story':
            if scene.get('character') != 'none':
                if not any(normalized(item) not in BACKGROUND_MOTION for item in motion):
                    errors.append(f'{prefix}: в motion нужно сюжетное действие героя')
                prompt = scene.get('video_prompt')
                if not isinstance(prompt, str) or not prompt.strip():
                    errors.append(f'{prefix}: опишите действие и реакцию в video_prompt')
        elif len(motion) > 2:
            errors.append(f'{prefix}: более двух локальных движений')
        refs = scene.get('references')
        if not isinstance(refs, list):
            errors.append(f'{prefix}: references должен быть массивом')
        else:
            for ref in refs:
                if not isinstance(ref, dict) or not isinstance(ref.get('role'), str) or ref['role'] not in ROLES or not isinstance(ref.get('path'), str) or not ref['path'].strip():
                    errors.append(f'{prefix}: некорректный референс (role/path)')
                    continue
                if ref['role'] == 'composition' and (not isinstance(ref.get('reason'), str) or not ref['reason'].strip()):
                    errors.append(f'{prefix}: указать reason для композиционного референса')
                if assets_root and not (Path(assets_root) / ref['path']).is_file():
                    errors.append(f'{prefix}: референс не найден: {ref["path"]}')
            if scene.get('character') not in (None, '', 'none') and not any(isinstance(r, dict) and r.get('role') == 'identity' for r in refs):
                errors.append(f'{prefix}: нет identity-референса')
        if len(errors) == before:
            valid.append((pos, scene))
    for j, (pos, scene) in enumerate(valid):
        if deliberate(scene):
            continue
        for older_pos, older in valid[:j]:
            delta = differences(older, scene)
            same_character = normalized(older['character']) == normalized(scene['character'])
            adjacent = pos == older_pos + 1
            if adjacent and delta < 2:
                errors.append(f'Сцены {older_pos}/{pos}: соседние композиции различаются только по {delta} параметрам')
            elif same_character and delta == 0:
                errors.append(f'Сцены {older_pos}/{pos}: повтор композиции одного героя')
            elif same_character and delta == 1:
                warnings.append(f'Сцены {older_pos}/{pos}: почти одинаковые появления героя')
    if history is not None:
        if not isinstance(history, dict) or not isinstance(history.get('episodes'), list):
            errors.append('Индекс выпусков должен содержать массив episodes')
        else:
            for episode in history['episodes']:
                if not isinstance(episode, dict) or episode.get('status') not in ('approved','published') or episode.get('episode_id') == data.get('episode_id'):
                    continue
                old_scenes = episode.get('scenes', [])
                if not isinstance(old_scenes, list):
                    warnings.append(f'Индекс: пропущены некорректные сцены {episode.get("episode_id")}')
                    continue
                for pos, scene in valid:
                    if deliberate(scene):
                        continue
                    for old in old_scenes:
                        if not isinstance(old, dict) or not all(isinstance(old.get(k), str) for k in (*FIELDS, 'character')):
                            continue
                        if normalized(old['character']) == normalized(scene['character']) and differences(old, scene) <= 1:
                            warnings.append(f'Сцена {pos}: близкая композиция в {episode.get("episode_id")} (кадр {old.get("id")})')
    return errors, warnings

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('storyboard', type=Path)
    parser.add_argument('--history', type=Path)
    parser.add_argument('--assets-root', type=Path, help='Проверять существование референсов относительно этого каталога')
    args = parser.parse_args()
    try:
        data = json.loads(args.storyboard.read_text(encoding='utf-8'))
        history = json.loads(args.history.read_text(encoding='utf-8')) if args.history else None
        errors, warnings = validate(data, history, args.assets_root)
    except (OSError, ValueError) as exc:
        print(f'Ошибка чтения JSON: {exc}')
        return 2
    for message in errors: print(f'ERROR: {message}')
    for message in warnings: print(f'WARN: {message}')
    print(f'Ошибок: {len(errors)}, предупреждений: {len(warnings)}')
    return 1 if errors else 0

if __name__ == '__main__':
    raise SystemExit(main())
