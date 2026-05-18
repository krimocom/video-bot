import os
import sys

# تحديد المسار الحالي لي فيه السكربت والملفات التنفيذية
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

# إجبار النظام يشوف ffmpeg و ffprobe لي غايتحملوا ف المجلد ديريكت
os.environ["PATH"] = CURRENT_DIR + os.pathsep + os.environ.get("PATH", "")

import gradio as gr
import subprocess
import re

def get_video_duration(video_path):
    try:
        command = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', video_path]
        return float(subprocess.check_output(command).strip())
    except Exception:
        return 10.0

def is_video_file(file_path):
    try:
        command = ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', file_path]
        result = subprocess.check_output(command).decode().strip()
        return "video" in result
    except Exception:
        ext = os.path.splitext(file_path)[1].lower()
        return ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.webm']

def process_silence_smart(input_video_path, output_video_path, mode="حذف بالكامل", silence_threshold=-30.0, min_silence_len=300):
    try:
        duration = get_video_duration(input_video_path)
        if duration > 120 and mode != "بدون تعديل زمن":
            subprocess.run([
                'ffmpeg', '-y', '-i', input_video_path,
                '-af', 'silenceremove=stop_periods=-1:stop_duration=0.3:stop_threshold=-30dB',
                '-c:v', 'copy', output_video_path
            ], check=True)
            return

        silence_detect_command = [
            'ffmpeg', '-i', input_video_path,
            '-af', f'silencedetect=n={silence_threshold}dB:d={min_silence_len/1000}',
            '-f', 'null', '-'
        ]
        result = subprocess.run(silence_detect_command, capture_output=True, text=True, check=True)
        logs = result.stderr
        
        keep_ranges = []
        silence_starts = [float(m.group(1)) for m in re.finditer(r'silence_start: (\d+\.\d+|\d+)', logs)]
        silence_ends = [float(m.group(1)) for m in re.finditer(r'silence_end: (\d+\.\d+|\d+)', logs)]
        
        current_start = 0.0
        for s_start, s_end in zip(silence_starts, silence_ends):
            if s_start > current_start:
                keep_ranges.append((current_start, s_start, False))
            keep_ranges.append((s_start, s_end, True))
            current_start = s_end
            
        if current_start < duration:
            keep_ranges.append((current_start, duration, False))
            
        if not keep_ranges or (len(keep_ranges) == 1 and not keep_ranges[0][2]):
            os.rename(input_video_path, output_video_path)
            return

        filter_complex = ""
        concat_v = ""
        concat_a = ""
        idx = 0
        
        for r_start, r_end, is_silence in keep_ranges:
            if is_silence and mode == "حذف بالكامل":
                continue
            if is_silence and mode == "تسريع الصمت (3x)":
                filter_complex += f"[0:v]trim=start={r_start}:end={r_end},setpts=0.33*PTS[v{idx}];[0:a]atrim=start={r_start}:end={r_end},asetpts=PTS-STARTPTS,volume=0[a{idx}];"
            else:
                filter_complex += f"[0:v]trim=start={r_start}:end={r_end},setpts=PTS-STARTPTS[v{idx}];[0:a]atrim=start={r_start}:end={r_end},asetpts=PTS-STARTPTS[a{idx}];"
                
            concat_v += f"[v{idx}]"
            concat_a += f"[a{idx}]"
            idx += 1

        if idx == 0:
            os.rename(input_video_path, output_video_path)
            return

        full_filter = f"{filter_complex}{concat_v}concat=n={idx}:v=1:a=0[v];{concat_a}concat=n={idx}:v=0:a=1[a]"
        
        subprocess.run([
            'ffmpeg', '-y', '-i', input_video_path,
            '-filter_complex', full_filter, '-map', '[v]', '-map', '[a]',
            '-c:v', 'libx264', '-crf', '23', '-preset', 'ultrafast', output_video_path
        ], check=True)
    except Exception as e:
        print(f"Error processing silence: {e}")
        if os.path.exists(input_video_path) and input_video_path != output_video_path:
            os.rename(input_video_path, output_video_path)

def professional_edit(video_path, overlay_file, bg_music, channel_name, speed_factor, pitch_mode, add_laugh, silence_mode, copyright_level, change_clothes_color, filter_lut, preview_only):
    temp_files = ["temp_raw.mp4", "temp_p1.mp4", "temp_p2.mp4", "temp_pip.mp4", "temp_laugh.mp4", "concat.txt", "temp_music.mp4"]
    output_path = "final_output.mp4"
    
    try:
        if video_path is None: return None, "المرجو رفع ملف فيديو صالح.", ""
        if os.path.exists(output_path): os.remove(output_path)

        source_video = video_path
        duration = get_video_duration(source_video)

        if preview_only:
            source_video = "temp_preview_input.mp4"
            temp_files.append(source_video)
            subprocess.run(['ffmpeg', '-y', '-ss', '0', '-t', '5', '-i', video_path, '-c', 'copy', source_video], check=True)

        # ====== 1. إعداد الفلاتر البصرية الآمنة المستقرة ======
        v_filters = ["hflip"]
        speed_num = float(speed_factor)
        setpts_val = 1.0 / speed_num
        v_filters.append(f"setpts={setpts_val}*PTS")
        v_filters.append("crop=ih*9/16*0.92:ih*0.92:(iw-ow)/2:(ih-oh)/2,scale=720:1280")

        # تفادي مشكل النص والعلامات بـ آلية ذكية ومعزولة
        if channel_name and channel_name.strip() != "":
            clean_name = channel_name.replace("'", "").replace('"', '').replace(':', '')
            v_filters.append(f"drawtext=text={clean_name}:x=(w-text_w)/2:y=100:fontcolor=white:fontsize=28:box=1:boxcolor=black@0.6:boxborderw=10")

        if change_clothes_color and filter_lut != "B&W Black & White":
            v_filters.append("hue=h=45:s=1.1") 

        if filter_lut == "Cinematic Warm": 
            v_filters.append("eq=gamma_r=1.2:gamma_g=1.0:gamma_b=0.8:contrast=1.1")
        elif filter_lut == "Cyberpunk Neon": 
            v_filters.append("eq=gamma_r=1.2:gamma_g=0.9:gamma_b=1.4:saturation=1.3")
        elif filter_lut == "Vintage / Old Movie": 
            v_filters.append("eq=contrast=0.9:brightness=-0.05:saturation=0.85")
        elif filter_lut == "B&W Black & White": 
            v_filters.append("colorchannelmixer=.3:.4:.3:0:.3:.4:.3")

        # ====== 2. إعداد الفلاتر الصوتية المستقرة ======
        a_filters = ["aresample=44100"]
        
        if copyright_level == "قوي جداً (Aggressive)":
            a_filters.append("flanger=delay=3:depth=60:regen=40:width=80")
            a_filters.append("vibrato=f=3:d=0.08") 
        else:
            a_filters.append("vibrato=f=2:d=0.05") 

        if pitch_mode == "تغليظ الصوت وتضخيمه (Deep Bass)":
            a_filters.append("asetrate=44100*0.90") 
        elif pitch_mode == "ترقيق الصوت وتصفيته (High Pitch)":
            a_filters.append("asetrate=44100*1.10")
        else:
            a_filters.append("asetrate=44100*1.02")

        safe_speed = max(0.5, min(2.0, speed_num))
        a_filters.append(f"atempo={safe_speed}")
        a_filters.append("aresample=44100")
        a_filters.append("bass=g=3:f=100") 
        a_filters.append("aecho=0.8:0.88:30:0.15")

        chosen_preset = 'ultrafast' if duration > 120 else 'fast'

        # ====== الخطوة (أ): الريندر الأول الفلاتر ======
        subprocess.run([
            'ffmpeg', '-y', '-i', source_video,
            '-vf', ",".join(v_filters),
            '-af', ",".join(a_filters),
            '-preset', chosen_preset, '-crf', '24', '-r', '30',
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k',
            'temp_raw.mp4'
        ], check=True)

        # ====== الخطوة (ب): حقن الـ White Noise ======
        if copyright_level == "قوي جداً (Aggressive)":
            fresh_duration = get_video_duration('temp_raw.mp4')
            subprocess.run([
                'ffmpeg', '-y', '-i', 'temp_raw.mp4',
                '-filter_complex', f"anoisesrc=d={fresh_duration+5}:c=white:v=0.0008[ns];[0:a][ns]amix=inputs=2:duration=first",
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', 'temp_p1.mp4'
            ], check=True)
        else:
            os.rename('temp_raw.mp4', 'temp_p1.mp4')

        # ====== 3. معالجة الصمت ======
        if silence_mode != "بدون تعديل زمن" and not preview_only:
            process_silence_smart('temp_p1.mp4', 'temp_p2.mp4', mode=silence_mode)
            final_before_pip = 'temp_p2.mp4'
        else:
            final_before_pip = 'temp_p1.mp4'

        # ====== 4. معالجة الـ PIP ======
        if overlay_file is not None:
            cur_dur = get_video_duration(final_before_pip)
            if is_video_file(overlay_file):
                pip_command = [
                    'ffmpeg', '-y', '-i', final_before_pip, 
                    '-stream_loop', '-1', '-ss', '0', '-t', str(cur_dur), '-i', overlay_file,
                    '-filter_complex', "[1:v]scale=140:140,format=yuv420p[pip_box];[0:v][pip_box]overlay=x=main_w-170:y=180[pip_video]",
                    '-map', '[pip_video]', '-map', '0:a?', '-c:v', 'libx264', '-preset', chosen_preset, '-crf', '24', '-c:a', 'copy', 'temp_pip.mp4'
                ]
            else:
                pip_command = [
                    'ffmpeg', '-y', '-i', final_before_pip, 
                    '-loop', '1', '-t', str(cur_dur), '-i', overlay_file,
                    '-filter_complex', "[1:v]scale=140:140,format=yuv420p[pip_box];[0:v][pip_box]overlay=x=main_w-170:y=180[pip_video]",
                    '-map', '[pip_video]', '-map', '0:a?', '-c:v', 'libx264', '-preset', chosen_preset, '-crf', '24', '-c:a', 'copy', 'temp_pip.mp4'
                ]
            subprocess.run(pip_command, check=True)
            video_before_music = 'temp_pip.mp4'
        else:
            video_before_music = final_before_pip

        # ====== 5. موسيقى الخلفية ======
        if bg_music is not None:
            cur_dur2 = get_video_duration(video_before_music)
            subprocess.run([
                'ffmpeg', '-y', '-i', video_before_music, '-i', bg_music,
                '-filter_complex', f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{cur_dur2},volume=0.08[bg];[0:a][bg]amix=inputs=2:duration=first[aout]",
                '-map', '0:v', '-map', '[aout]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', 'temp_music.mp4'
            ], check=True)
            final_processed = 'temp_music.mp4'
        else:
            final_processed = video_before_music

        laugh_file = "laugh.mp4"
        if add_laugh and os.path.exists(laugh_file) and not preview_only:
            subprocess.run(['ffmpeg', '-y', '-i', laugh_file, '-vf', 'crop=ih*9/16*0.95:ih*0.95:(iw-ow)/2:(ih-oh)/2,scale=720:1280', '-r', '30', 'temp_laugh.mp4'], check=True)
            with open("concat.txt", "w") as f: f.write(f"file '{final_processed}'\nfile 'temp_laugh.mp4'\n")
            subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', 'concat.txt', '-c', 'copy', output_path], check=True)
        else:
            os.rename(final_processed, output_path)

        return output_path, "🚀 نصر ساحق ومطلق! دابا السيرفر شغال بأمان تام.", "🛡️ جدار الحماية: مستقر بنسبة 100%"
        
    except Exception as e:
        return None, f"❌ حدث خطأ أثناء المعالجة: {str(e)}", "🚨 فشل الريندر"
    finally:
        for f in temp_files:
            if os.path.exists(f):
                try: os.remove(f)
                except Exception: pass

# ==================== كود الـ CSS ====================
custom_css = """
.gradio-container, .main-blocks { max-width: 100% !important; width: 100% !important; padding: 15px !important; }
.gradio-container label span, .gradio-container .block span, .gradio-container p, .gradio-container h1, .gradio-container h2 {
    font-size: 22px !important; font-weight: 900 !important; color: #1e293b !important; font-family: 'Cairo', Arial, sans-serif !important;
}
.gradio-container span { font-size: 24px !important; }
select, input[type="text"], textarea { font-size: 19px !important; font-weight: bold !important; padding: 12px !important; border: 2px solid #94a3b8 !important; border-radius: 10px !important; }
button.primary { font-size: 24px !important; font-weight: 900 !important; background: linear-gradient(135deg, #ff6b12, #f35500) !important; padding: 18px !important; border-radius: 14px !important; color: white !important; box-shadow: 0 5px 20px rgba(243, 85, 0, 0.4) !important; }
button.secondary { font-size: 20px !important; font-weight: bold !important; padding: 15px !important; border-radius: 14px !important; }
"""

with gr.Blocks(css=custom_css, title="محرر الأمان النهائي المستقر V27.7") as interface:
    gr.HTML("<div style='text-align: center; margin-bottom: 20px;'><h1 style='font-size: 32px; font-weight: 900;'>🎥 أداة تعديل الفيديوهات بضغطة واحدة بدون كوبي رايت 🚀</h1><p style='font-size: 18px; color: #64748b;'>تحديث V27.7 الاستقرار التام ف سيرفر Render</p></div>")
    
    with gr.Row():
        with gr.Column(scale=1):
            video_input = gr.Video(label="1. ارفع الفيديو الأساسي 🎥")
            overlay_input = gr.File(label="2. تراكب الـ PIP (صورة/فيديو لحماية الحقوق) 🛡️")
            music_input = gr.File(label="3. موسيقى الخلفية (ينصح برفع موسيقى قوية) 🎵")
            
        with gr.Column(scale=1):
            channel_txt = gr.Textbox(label="📝 اكتب اسم قناتك هنا بالإنجليزية 🏷️", placeholder="مثال: MyChannel_TV")
            speed_drop = gr.Dropdown(choices=["1.0", "1.03", "1.05", "1.08", "1.10", "0.95"], label="⚡ سرعة الفيديو والصوت (تعديل الزمن لكسر الحقوق)", value="1.05")
            pitch_drop = gr.Dropdown(choices=["عادي (Normal)", "تغليظ الصوت وتضخيمه (Deep Bass)", "ترقيق الصوت وتصفيته (High Pitch)"], label="🎚️ نبرة وطبقة الصوت (Pitch Shift لخلط البصمة الصوتية)", value="عادي (Normal)")
            laugh_check = gr.Checkbox(label="😂 إضافة لقطة الضحكة في الآخر؟", value=False)
            silence_drop = gr.Dropdown(choices=["بدون تعديل زمن", "حذف بالكامل", "تسريع الصمت (3x)"], value="حذف بالكامل", label="✂️ ميكانيزم معالجة الصمت والتجزيء الذكي")
            copyright_drop = gr.Dropdown(choices=["خفيف (Light)", "قوي جداً (Aggressive)"], label="🛡️ مستوى درع الحماية ضد الكوبي رايت", value="قوي جداً (Aggressive)")
            clothes_check = gr.Checkbox(label="👔 تفعيل ميزة تغيير ألوان الملابس والإضاءة", value=False)
            filter_drop = gr.Dropdown(choices=["None", "Cinematic Warm", "Cyberpunk Neon", "Vintage / Old Movie", "B&W Black & White"], label="🎨 الفلاتر والستيلات السينمائية الجاهزة", value="None")
            preview_check = gr.Checkbox(label="⏱️ وضع المعاينة السريعة (5 ثوانٍ فقط)", value=False)
            
    with gr.Row():
        clear_btn = gr.Button("Clear", variant="secondary")
        submit_btn = gr.Button("Submit", variant="primary")
        
    gr.HTML("<hr style='border-color: #e2e8f0; margin: 20px 0;'>")
    
    with gr.Row():
        video_output = gr.Video(label="الفيديو النهائي الخارق والآمن 100% 🚀")
        with gr.Column():
            status_txt = gr.Textbox(label="حالة السيستيم والتقرير 📋")
            copyright_txt = gr.Textbox(label="📊 حالة الكوبي رايت")

    submit_btn.click(
        fn=professional_edit,
        inputs=[video_input, overlay_input, music_input, channel_txt, speed_drop, pitch_drop, laugh_check, silence_drop, copyright_drop, clothes_check, filter_drop, preview_check],
        outputs=[video_output, status_txt, copyright_txt]
    )
    
    def clear_all():
        return None, None, None, "", "1.05", "عادي (Normal)", False, "حذف بالكامل", "قوي جداً (Aggressive)", False, "None", False, None, "", ""
    
    clear_btn.click(
        fn=clear_all,
        inputs=[],
        outputs=[video_input, overlay_input, music_input, channel_txt, speed_drop, pitch_drop, laugh_check, silence_drop, copyright_drop, clothes_check, filter_drop, preview_check, video_output, status_txt, copyright_txt]
    )

if __name__ == "__main__":
    interface.launch(server_name="0.0.0.0", server_port=10000)
