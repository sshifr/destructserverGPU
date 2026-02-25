import argparse
import cv2
import numpy as np
import os
import shutil
from deepface import DeepFace
from mtcnn import MTCNN
import json
import base64
import sys

def send_frame_to_stdout(frame, frame_number=None, total_frames=None):
    """Отправляет кадр с разметкой в stdout (JSON + base64) для отображения в модалке"""
    try:
        ok, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ok:
            return
        frame_base64 = base64.b64encode(buffer).decode('utf-8')
        message = {
            'status': 'frame',
            'image': frame_base64,
            'frame_number': frame_number,
            'total_frames': total_frames
        }
        print(json.dumps(message), flush=True)
    except Exception as e:
        print(f"Error sending frame: {e}", file=sys.stderr)

def ensure_dir(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)
    else:
        # Очищаем директорию, если она существует
        for item in os.listdir(directory):
            item_path = os.path.join(directory, item)
            if os.path.isfile(item_path):
                os.unlink(item_path)
            elif os.path.isdir(item_path):
                shutil.rmtree(item_path)

def process_emotions(frame, detector):
    try:
        if frame is None:
            return frame, []

        # MTCNN ожидает RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Находим лица на кадре
        faces = detector.detect_faces(rgb_frame)
        
        emotions_data = []
        for face in faces:
            x, y, w, h = face['box']
            # Увеличиваем область лица для лучшего распознавания эмоций
            x = max(0, x - int(w * 0.1))
            y = max(0, y - int(h * 0.1))
            w = int(w * 1.2)
            h = int(h * 1.2)
            
            # Обрезаем лицо
            face_img = frame[y:y+h, x:x+w]
            
            if face_img.size == 0:
                continue

            # Слишком маленькие лица дают мусорные эмоции
            if face_img.shape[0] < 20 or face_img.shape[1] < 20:
                continue
                
            # Анализируем эмоции
            result = DeepFace.analyze(
                face_img,
                actions=['emotion'],
                enforce_detection=False,
                silent=True
            )
            
            # Получаем эмоции
            analysis = result[0] if isinstance(result, list) and result else result
            emotions = analysis.get('emotion', {}) if isinstance(analysis, dict) else {}
            dominant_emotion = analysis.get('dominant_emotion') if isinstance(analysis, dict) else None

            if not dominant_emotion:
                continue
            
            # Добавляем информацию о лице и эмоциях
            emotions_data.append({
                'box': [x, y, w, h],
                'emotions': emotions,
                'dominant_emotion': dominant_emotion
            })
            
            # Рисуем рамку и подпись
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 3)
            
            # Добавляем фон для текста
            text = dominant_emotion
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 2.0  # Значительно увеличили размер шрифта
            thickness = 3
            (text_width, text_height), _ = cv2.getTextSize(text, font, font_scale, thickness)
            
            # Рисуем фон для текста
            cv2.rectangle(frame, 
                        (x, y - text_height - 20), 
                        (x + text_width + 20, y), 
                        (0, 0, 0), 
                        -1)
            
            # Рисуем текст
            cv2.putText(frame, 
                       text, 
                       (x + 10, y - 10),
                       font, 
                       font_scale, 
                       (0, 255, 0),
                       thickness)
            
            # Выводим информацию в логи
            print(f"\nОбнаружено лицо с эмоциями:")
            print(f"Доминирующая эмоция: {dominant_emotion}")
            print("Детальные оценки эмоций:")
            for emotion, score in emotions.items():
                print(f"- {emotion}: {score:.2f}%")
            
        return frame, emotions_data
    except Exception as e:
        print(f"Error in emotion detection: {str(e)}")
        return frame, []

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=str, required=True, help='Path to image or video')
    parser.add_argument('--save', action='store_true', help='Save results to video/image')
    parser.add_argument('--show', action='store_true', help='Show detection window')
    parser.add_argument('--project', type=str, default='../runs/detect', help='Save results to project/name')
    parser.add_argument('--name', type=str, default='emotions', help='Save results to project/name')
    parser.add_argument('--stream-frames', action='store_true', help='Stream frames with emotions to stdout')
    args = parser.parse_args()

    # Инициализируем детектор лиц
    detector = MTCNN()
    
    # Создаем выходную директорию
    output_dir = os.path.join(args.project, args.name)
    ensure_dir(output_dir)
    print(f"Output directory: {output_dir}")

    # Проверяем, является ли источник изображением или видео
    is_image = args.source.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp'))
    
    if is_image:
        # Обработка изображения
        print(f"\nОбработка изображения: {args.source}")
        frame = cv2.imread(args.source)
        if frame is None:
            print(f"Error: cannot read image: {args.source}", file=sys.stderr)
            sys.exit(2)
        
        # Обрабатываем эмоции
        processed_frame, emotions_data = process_emotions(frame, detector)

        # Стримим кадр с эмоциями в модалку
        if args.stream_frames and processed_frame is not None:
            send_frame_to_stdout(processed_frame, frame_number=1, total_frames=1)
        
        # Сохраняем результаты
        if args.save:
            base_name = os.path.splitext(os.path.basename(args.source))[0]
            output_path = os.path.join(output_dir, f"{base_name}.jpg")
            cv2.imwrite(output_path, processed_frame)
            
            # Сохраняем данные об эмоциях в JSON
            emotions_path = os.path.join(output_dir, 'emotions.json')
            with open(emotions_path, 'w') as f:
                json.dump(emotions_data, f, indent=4)
            
            print(f"\nРезультаты сохранены:")
            print(f"- Изображение: {output_path}")
            print(f"- Данные об эмоциях: {emotions_path}")
        
        # Показываем результат
        if args.show:
            cv2.imshow('Emotion Detection', processed_frame)
            cv2.waitKey(3000)  # Show for 3 seconds
            cv2.destroyAllWindows()
            
    else:
        # Обработка видео
        print(f"\nОбработка видео: {args.source}")
        cap = cv2.VideoCapture(args.source)
        if not cap.isOpened():
            print(f"Error opening video source: {args.source}")
            return

        # Получаем свойства видео
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # Инициализируем видеозапись
        if args.save:
            output_filename = os.path.basename(args.source)
            output_path = os.path.join(output_dir, output_filename)
            print(f"Saving to: {output_path}")
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        frame_count = 0
        all_emotions = []

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame_count += 1
            print(f"\nОбработка кадра {frame_count}/{total_frames}")

            # Обрабатываем эмоции
            processed_frame, emotions_data = process_emotions(frame, detector)
            all_emotions.extend(emotions_data)
            
            # Стримим покадрово в модалку
            if args.stream_frames and processed_frame is not None:
                send_frame_to_stdout(processed_frame, frame_number=frame_count, total_frames=total_frames or None)
            
            if args.save:
                out.write(processed_frame)
            
            if args.show:
                cv2.imshow('Emotion Detection', processed_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        # Сохраняем все эмоции в JSON
        if args.save:
            emotions_path = os.path.join(output_dir, 'emotions.json')
            with open(emotions_path, 'w') as f:
                json.dump(all_emotions, f, indent=4)
            
            print(f"\nРезультаты сохранены:")
            print(f"- Видео: {output_path}")
            print(f"- Данные об эмоциях: {emotions_path}")

        # Очистка
        cap.release()
        if args.save:
            out.release()
        if args.show:
            cv2.destroyAllWindows()

        print(f"\nОбработка видео завершена. Результаты сохранены в: {output_dir}")

if __name__ == '__main__':
    main() 