import os
import sys

# إعداد مسارات الـ ffmpeg المدمجة ف السيرفر
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
os.environ["PATH"] = CURRENT_DIR + os.pathsep + os.environ.get("PATH", "")

import gradio as gr
import subprocess

def build_edit_filters(change_clothes, speed_factor, pitch_val):
    v_filters = []
    
    # 1. تعديل السرعة (PTS) هي الأولى
    speed_num = float(speed_factor)
    setpts_val = 1.0 / speed_num
    v_filters.append(f"setpts={setpts_val}*PTS")
    
    # 2. قلب الفيديو أفقياً وتعديل الحجم (Crop) لكسر الحقوق البصرية
    v_filters.append("hflip")
    v_filters.append("crop=ih*9/16*0.95:ih*0.95:(iw-ow)/2:(ih-oh)/2,scale=720:1280")
    
    # 3. تغيير لون الملابس والإضاءة بالكامل
    if change_clothes:
        v_filters.append("hue=h=60:s=1.2") 
        v_filters.append("eq=contrast=1.1:brightness=0.02:saturation=1.2")

    # تركيب الفلاتر الصوتية لحماية بصمة الصوت
    a_filters = ["aresample=44100"]
    a_filters.append(f"asetrate=44100*{pitch_val}")
    a_filters.append(f"atempo={speed_num}")
    a_filters.append("aresample=44100")

    return ",".join(v_filters), ",".join(a_filters)

def process_video_clean(video_path, change_clothes, speed_factor, pitch_mode):
    output_path = "final_output.mp4"
    if video_path is None:
        return None, "المرجو رفع ملف فيديو صالح.", "🚨 خطأ ف الإدخال"
        
    if os.path.exists(output_path):
        try: os.remove(output_path)
        except Exception: pass

    pitch_val = "1.03"
    if pitch_mode == "تغليظ الصوت (Deep Bass)":
        pitch_val = "0.90"
    elif pitch_mode == "ترقيق الصوت (High Pitch)":
        pitch_val = "1.10"

    v_f, a_f = build_edit_filters(change_clothes, speed_factor, pitch_val)

    try:
        # تشغيل السكربت بأمر نظيف وخفيف بزاف مستحيل يبلوكي
        command = [
            'ffmpeg', '-y', '-i', video_path,
            '-vf', v_f,
            '-af', a_f,
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
            '-c:a', 'aac', '-b:a', '96k', '-ac', '2',
            output_path
        ]
        
        subprocess.run(command, check=True)
        return output_path, "🚀 نصر ساحق! الفيديو تعدل وتكسرت الحقوق ديالو بخفة تامة.", "🛡️ السيستيم: مستقر 100%"
    except Exception as e:
        return None, f"❌ حدث مشكل أثناء المعالجة: {str(e)}", "🚨 فشل العملية"

# ==================== واجهة المستخدم Gradio UI ====================
with gr.Blocks(title="محرر كسر الحقوق السريع V3.2") as interface:
    gr.HTML("<div style='text-align: center; margin-bottom: 15px;'><h1 style='font-size: 28px; font-weight: 900;'>🎥 محرر الفيديو السريع والآمن ضد الكوبي رايت 🚀</h1><p style='font-size: 16px; color: #64748b;'>تحديث V3.2 النسخة فائقة الخفة والاستقرار</p></div>")
    
    with gr.Row():
        with gr.Column():
            video_input = gr.Video(label="1. ارفع الفيديو الأساسي هنا 📁")
            change_clothes = gr.Checkbox(label="👔 تفعيل ميزة تغيير ألوان الملابس والإضاءة", value=True)
            speed_drop = gr.Dropdown(choices=["1.0", "1.03", "1.05", "1.08", "1.10"], label="⚡ سرعة الفيديو والصوت", value="1.05")
            pitch_drop = gr.Dropdown(choices=["عادي (Normal)", "تغليظ الصوت (Deep Bass)", "ترقيق الصوت (High Pitch)"], label="🎚️ طبقة ونبرة الصوت", value="عادي (Normal)")
            submit_btn = gr.Button("اضغط هنا لبدء معالجة الفيديو 🚀", variant="primary")

    gr.HTML("<hr style='margin: 20px 0;'>")
    
    with gr.Row():
        video_output = gr.Video(label="📥 الفيديو النهائي الجاهز للتحميل")
        with gr.Column():
            status_txt = gr.Textbox(label="📋 تقرير وحالة المعالجة")
            sys_txt = gr.Textbox(label="📊 حالة السيرفر")

    submit_btn.click(
        fn=process_video_clean,
        inputs=[video_input, change_clothes, speed_drop, pitch_drop],
        outputs=[video_output, status_txt, sys_txt]
    )

if __name__ == "__main__":
    interface.launch(server_name="0.0.0.0", server_port=10000)
