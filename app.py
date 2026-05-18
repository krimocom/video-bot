import os
import sys

# إعداد مسارات الـ ffmpeg المدمجة ف السيرفر
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
os.environ["PATH"] = CURRENT_DIR + os.pathsep + os.environ.get("PATH", "")

import gradio as gr
import subprocess

def get_video_duration(video_path):
    try:
        command = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', video_path]
        return float(subprocess.check_output(command).strip())
    except Exception:
        return 10.0

def build_edit_filters(video_path, channel_name, change_clothes, speed_factor, pitch_val, add_progress):
    v_filters = []
    
    # 1. أول حاجة: تعديل السرعة (PTS) هي الأولى باش يتضبط الوقت د الفيديو كاملو
    speed_num = float(speed_factor)
    setpts_val = 1.0 / speed_num
    v_filters.append(f"setpts={setpts_val}*PTS")
    
    # 2. قلب الفيديو أفقياً وتعديل الحجم (Crop)
    v_filters.append("hflip")
    v_filters.append("crop=ih*9/16*0.95:ih*0.95:(iw-ow)/2:(ih-oh)/2,scale=720:1280")
    
    # 3. تغيير لون الملابس والإضاءة
    if change_clothes:
        v_filters.append("hue=h=60:s=1.2") 
        v_filters.append("eq=contrast=1.1:brightness=0.02:saturation=1.2")

    # 4. إضافة المربع الأسود واسم القناة (تجنب الرموز وعلامات التنصيص ف النص)
    if channel_name and channel_name.strip() != "":
        clean_name = channel_name.replace("'", "").replace('"', '').replace(':', '')
        v_filters.append("drawbox=y=80:h=60:color=black@0.6:t=fill")
        v_filters.append(f"drawtext=text='{clean_name}':x=(w-text_w)/2:y=95:fontcolor=white:fontsize=24")

    # 5. كود الـ Progress Bar السحري والمضمون (بدون قسمة على صفر)
    if add_progress:
        duration = get_video_duration(video_path)
        # تعديل المدة على حساب السرعة الجديدة
        new_duration = duration * setpts_val
        # رسم الخط الأحمر كيتزاد على حساب الوقت بلا أي بلوكاج
        v_filters.append(f"drawbox=x=0:y=ih-15:w='iw*(t/{new_duration})':h=15:color=red:t=fill")

    # تركيب الفلاتر الصوتية لحماية بصمة الصوت
    a_filters = ["aresample=44100"]
    a_filters.append(f"asetrate=44100*{pitch_val}")
    a_filters.append(f"atempo={speed_num}")
    a_filters.append("aresample=44100")

    return ",".join(v_filters), ",".join(a_filters)

def process_video_clean(video_path, channel_name, change_clothes, speed_factor, pitch_mode, add_progress):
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

    v_f, a_f = build_edit_filters(video_path, channel_name, change_clothes, speed_factor, pitch_val, add_progress)

    try:
        # تشغيل السكربت بأمر نظيف وسريع جداً
        command = [
            'ffmpeg', '-y', '-i', video_path,
            '-vf', v_f,
            '-af', a_f,
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '26',
            '-c:a', 'aac', '-b:a', '96k', '-ac', '2',
            output_path
        ]
        
        subprocess.run(command, check=True)
        return output_path, "🚀 نصر مطلق وسريع! الفيديو تعدل بالكامل وبالمتطلبات الجديدة.", "🛡️ السيستيم: مستقر 100%"
    except Exception as e:
        return None, f"❌ حدث مشكل أثناء معالجة الفلاتر: {str(e)}", "🚨 فشل العملية"

# ==================== واجهة المستخدم Gradio UI ====================
with gr.Blocks(title="محرر كسر الحقوق الخفيف V3.1") as interface:
    gr.HTML("<div style='text-align: center; margin-bottom: 15px;'><h1 style='font-size: 28px; font-weight: 900;'>🎥 محرر الفيديو السريع والآمن ضد الكوبي رايت 🚀</h1><p style='font-size: 16px; color: #64748b;'>تحديث V3.1 مصلّح من أخطاء الحساب والـ Progress Bar</p></div>")
    
    with gr.Row():
        with gr.Column():
            video_input = gr.Video(label="1. ارفع الفيديو الأساسي هنا 📁")
            channel_txt = gr.Textbox(label="📝 اسم القناة (اكتبه بالإنجليزية لتفادي الأخطاء)", placeholder="مثال: KARIM_TV")
            change_clothes = gr.Checkbox(label="👔 تفعيل ميزة تغيير ألوان الملابس والإضاءة", value=True)
            add_progress = gr.Checkbox(label="📊 إضافة خط الـ Progress Bar الأحمر أسفل الفيديو", value=True)
            
        with gr.Column():
            speed_drop = gr.Dropdown(choices=["1.0", "1.03", "1.05", "1.08", "1.10"], label="⚡ سرعة الفيديو", value="1.05")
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
        inputs=[video_input, channel_txt, change_clothes, speed_drop, pitch_drop, add_progress],
        outputs=[video_output, status_txt, sys_txt]
    )

if __name__ == "__main__":
    interface.launch(server_name="0.0.0.0", server_port=10000)
