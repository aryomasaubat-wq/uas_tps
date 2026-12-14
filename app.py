"""
app.py — Aplikasi Web Flask Utama.
Sistem Manajemen Proyek berbasis PERT, CPM, dan Gantt Chart.
UAS Teknik Pemodelan & Simulasi — Universitas Timor 2026.
"""

import os
import io
from flask import (
    Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file, Response
)
from core.models import (
    validasi_proyek, buat_proyek_baru, validasi_aktivitas, buat_aktivitas,
    cek_siklus_setelah_perubahan, hapus_referensi_predecessor,
    peringatan_jumlah_aktivitas
)
from core.storage import (
    simpan_proyek, muat_proyek, hapus_proyek, daftar_proyek, proyek_ada
)
from core.cpm import hitung_cpm, format_hasil_cpm, format_jalur_kritis
from core.pert import analisis_pert
from viz.network import (
    buat_diagram_aon, buat_diagram_aon_figure,
    ekspor_network_html_standalone, ekspor_network_png_bytes, ekspor_network_svg_bytes
)
from viz.gantt import (
    buat_gantt_figure, render_gantt_html_div,
    ekspor_gantt_html_standalone, ekspor_gantt_png_bytes
)
from viz.pert_chart import buat_kurva_pert_figure, render_kurva_pert_html_div
from core.simulation import (
    MODE_PERUBAHAN, TIPE_SKENARIO, TIPE_SKENARIO_FORM, analisis_sensitivitas,
    bandingkan_jadwal, buat_skenario, duplikasi_skenario, format_perubahan,
    hitung_skenario, id_skenario_berikutnya, validasi_skenario,
)
from reports.data import kumpulkan_data_laporan
from reports.pdf_report import buat_pdf_bytes
from reports.excel_report import buat_xlsx_bytes

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "uas_tps_pert_cpm_2026_secret_key")

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'projects')
os.makedirs(DATA_DIR, exist_ok=True)


# ============================================================
# Helper Proyek Aktif
# ============================================================

def get_proyek_aktif():
    """
    Mengambil data proyek aktif berdasarkan session['active_project_id'].
    Jika proyek belum dipilih, otomatis mengaktifkan 'PRJ 01' (atau proyek pertama yang ada).
    """
    proj_id = session.get('active_project_id')
    if not proj_id:
        if proyek_ada('PRJ 01', data_dir=DATA_DIR):
            proj_id = 'PRJ 01'
            session['active_project_id'] = proj_id
        else:
            projs = daftar_proyek(data_dir=DATA_DIR)
            if projs:
                proj_id = projs[0]['id']
                session['active_project_id'] = proj_id
            else:
                return None
    try:
        return muat_proyek(proj_id, data_dir=DATA_DIR)
    except Exception:
        session.pop('active_project_id', None)
        return None


@app.context_processor
def inject_active_project():
    """Menyediakan data proyek aktif secara global ke semua template Jinja2."""
    proyek = get_proyek_aktif()
    return {
        'active_project': proyek,
        'active_project_info': proyek['project'] if proyek else None,
        'projects_list': daftar_proyek(data_dir=DATA_DIR)
    }


# ============================================================
# 1. Dashboard
# ============================================================

@app.route('/')
def dashboard():
    """Halaman Dashboard: ringkasan KPI proyek aktif atau instruksi awal."""
    proyek = get_proyek_aktif()
    if not proyek:
        return render_template('dashboard.html', title='Dashboard', summary=None)

    activities = proyek.get('activities', [])
    kpi = {
        'total_activities': len(activities),
        'warning_count': peringatan_jumlah_aktivitas(len(activities)),
        'cpm': None,
        'pert': None,
        'error': None
    }

    if activities:
        try:
            res_cpm = hitung_cpm(activities)
            kpi['cpm'] = {
                'durasi': res_cpm['durasi_proyek'],
                'total_kritis': len(res_cpm['aktivitas_kritis']),
                'jalur_kritis': [" → ".join(j) for j in res_cpm['jalur_kritis']],
            }
            target = proyek['project'].get('target', res_cpm['durasi_proyek'])
            res_pert = analisis_pert(activities, target=target, hasil_cpm_awal=res_cpm)
            kpi['pert'] = {
                'te_proyek': res_pert['te_proyek'],
                'sigma_proyek': res_pert['sigma_proyek'],
                'z_score': res_pert['z_score'],
                'probabilitas': res_pert['persentase_probabilitas'],
                'interpretasi': res_pert['interpretasi']
            }
        except Exception as e:
            kpi['error'] = f"Gagal menghitung ringkasan: {e}"

    return render_template('dashboard.html', title='Dashboard', summary=kpi)


# ============================================================
# 2. Manajemen Proyek
# ============================================================

@app.route('/projects', methods=['GET', 'POST'])
def projects():
    """Daftar proyek & formulir tambah proyek baru."""
    if request.method == 'POST':
        data = {
            'id': request.form.get('id', ''),
            'name': request.form.get('name', ''),
            'description': request.form.get('description', ''),
            'start_date': request.form.get('start_date', ''),
            'target': request.form.get('target', ''),
            'time_unit': request.form.get('time_unit', 'hari'),
        }
        all_projects = daftar_proyek(data_dir=DATA_DIR)
        existing_ids = [p['id'] for p in all_projects]

        errors = validasi_proyek(data, id_proyek_lain=existing_ids)
        if errors:
            for err in errors:
                flash(err, 'error')
            return render_template('projects.html', title='Manajemen Proyek', form_data=data, projects=all_projects)

        proyek_baru = buat_proyek_baru(data)
        try:
            simpan_proyek(proyek_baru, data_dir=DATA_DIR)
            session['active_project_id'] = proyek_baru['project']['id']
            flash(f"Proyek '{proyek_baru['project']['name']}' berhasil dibuat dan dijadikan proyek aktif.", 'success')
            return redirect(url_for('projects'))
        except Exception as e:
            flash(f"Gagal menyimpan proyek: {e}", 'error')

    all_projects = daftar_proyek(data_dir=DATA_DIR)
    return render_template('projects.html', title='Manajemen Proyek', projects=all_projects)


@app.route('/projects/<project_id>/select', methods=['POST'])
def select_project(project_id):
    """Pilih proyek aktif."""
    if proyek_ada(project_id, data_dir=DATA_DIR):
        session['active_project_id'] = project_id
        flash(f"Proyek aktif diubah ke '{project_id}'.", 'success')
    else:
        flash(f"Proyek '{project_id}' tidak ditemukan.", 'error')
    return redirect(request.referrer or url_for('projects'))


@app.route('/projects/<project_id>/edit', methods=['GET', 'POST'])
def edit_project(project_id):
    """Edit metadata proyek."""
    try:
        proyek = muat_proyek(project_id, data_dir=DATA_DIR)
    except Exception:
        flash(f"Proyek '{project_id}' tidak ditemukan.", 'error')
        return redirect(url_for('projects'))

    if request.method == 'POST':
        data = {
            'id': project_id,  # ID tidak diubah saat edit
            'name': request.form.get('name', ''),
            'description': request.form.get('description', ''),
            'start_date': request.form.get('start_date', ''),
            'target': request.form.get('target', ''),
            'time_unit': request.form.get('time_unit', 'hari'),
        }
        errors = validasi_proyek(data, id_proyek_lain=[])
        if errors:
            for err in errors:
                flash(err, 'error')
            return render_template('project_edit.html', title='Edit Proyek', project=data)

        proyek['project']['name'] = data['name'].strip()
        proyek['project']['description'] = data['description'].strip()
        proyek['project']['start_date'] = data['start_date'].strip()
        proyek['project']['target'] = float(data['target'])
        proyek['project']['time_unit'] = data['time_unit'].strip().lower()

        try:
            simpan_proyek(proyek, data_dir=DATA_DIR)
            flash(f"Proyek '{project_id}' berhasil diperbarui.", 'success')
            return redirect(url_for('projects'))
        except Exception as e:
            flash(f"Gagal menyimpan perubahan proyek: {e}", 'error')

    return render_template('project_edit.html', title='Edit Proyek', project=proyek['project'])


@app.route('/projects/<project_id>/delete', methods=['POST'])
def delete_project(project_id):
    """Hapus file proyek."""
    if hapus_proyek(project_id, data_dir=DATA_DIR):
        if session.get('active_project_id') == project_id:
            session.pop('active_project_id', None)
        flash(f"Proyek '{project_id}' berhasil dihapus.", 'success')
    else:
        flash(f"Gagal menghapus: proyek '{project_id}' tidak ditemukan.", 'error')
    return redirect(url_for('projects'))


# ============================================================
# 3. Data Aktivitas
# ============================================================

@app.route('/activities', methods=['GET', 'POST'])
def activities():
    """Daftar aktivitas & formulir tambah aktivitas."""
    proyek = get_proyek_aktif()
    if not proyek:
        flash("Silakan pilih atau buat proyek aktif terlebih dahulu.", "warning")
        return redirect(url_for('projects'))

    existing_activities = proyek.get('activities', [])
    existing_ids = [act['id'] for act in existing_activities]

    if request.method == 'POST':
        selected_preds = request.form.getlist('predecessors')
        dur_raw = request.form.get('duration', '').strip()
        a_raw = request.form.get('a', '').strip()
        m_raw = request.form.get('m', '').strip()
        b_raw = request.form.get('b', '').strip()

        # Jika a, m, atau b kosong dan duration valid, hitung otomatis:
        # a = m - (20% * m), m = durasi CPM, b = m + (40% * m)
        if dur_raw and (not a_raw or not m_raw or not b_raw):
            try:
                m_num = float(dur_raw)
                if not m_raw:
                    m_raw = str(m_num)
                if not a_raw:
                    a_raw = str(round(m_num - (0.20 * m_num), 2))
                if not b_raw:
                    b_raw = str(round(m_num + (0.40 * m_num), 2))
            except (ValueError, TypeError):
                pass

        data = {
            'id': request.form.get('id', ''),
            'name': request.form.get('name', ''),
            'predecessors': selected_preds,
            'duration': dur_raw,
            'a': a_raw,
            'm': m_raw,
            'b': b_raw,
        }

        errors = validasi_aktivitas(data, existing_ids)

        if not errors:
            calon_act = buat_aktivitas(data)
            pesan_siklus = cek_siklus_setelah_perubahan(existing_activities, calon_act)
            if pesan_siklus:
                errors.append(pesan_siklus)

        if errors:
            for err in errors:
                flash(err, 'error')
            return render_template('activities.html', title='Data Aktivitas',
                                   activities=existing_activities, form_data=data)

        aktivitas_baru = buat_aktivitas(data)
        existing_activities.append(aktivitas_baru)
        proyek['activities'] = existing_activities

        try:
            simpan_proyek(proyek, data_dir=DATA_DIR)
            flash(f"Aktivitas '{aktivitas_baru['id']} - {aktivitas_baru['name']}' berhasil ditambahkan.", "success")
            return redirect(url_for('activities'))
        except Exception as e:
            flash(f"Gagal menyimpan data aktivitas: {e}", "error")

    warning_count = peringatan_jumlah_aktivitas(len(existing_activities))
    return render_template('activities.html', title='Data Aktivitas',
                           activities=existing_activities, warning_count=warning_count)


@app.route('/activities/<activity_id>/edit', methods=['GET', 'POST'])
def edit_activity(activity_id):
    """Edit satu aktivitas yang ada."""
    proyek = get_proyek_aktif()
    if not proyek:
        flash("Silakan pilih proyek aktif terlebih dahulu.", "warning")
        return redirect(url_for('projects'))

    activities = proyek.get('activities', [])
    act_target = next((a for a in activities if a['id'] == activity_id), None)
    if not act_target:
        flash(f"Aktivitas '{activity_id}' tidak ditemukan.", "error")
        return redirect(url_for('activities'))

    existing_ids = [a['id'] for a in activities]

    if request.method == 'POST':
        selected_preds = request.form.getlist('predecessors')
        dur_raw = request.form.get('duration', '').strip()
        a_raw = request.form.get('a', '').strip()
        m_raw = request.form.get('m', '').strip()
        b_raw = request.form.get('b', '').strip()

        # Jika a, m, atau b kosong dan duration valid, hitung otomatis:
        # a = m - (20% * m), m = durasi CPM, b = m + (40% * m)
        if dur_raw and (not a_raw or not m_raw or not b_raw):
            try:
                m_num = float(dur_raw)
                if not m_raw:
                    m_raw = str(m_num)
                if not a_raw:
                    a_raw = str(round(m_num - (0.20 * m_num), 2))
                if not b_raw:
                    b_raw = str(round(m_num + (0.40 * m_num), 2))
            except (ValueError, TypeError):
                pass

        data = {
            'id': activity_id,
            'name': request.form.get('name', ''),
            'predecessors': selected_preds,
            'duration': dur_raw,
            'a': a_raw,
            'm': m_raw,
            'b': b_raw,
        }

        errors = validasi_aktivitas(data, existing_ids, edit_id=activity_id)

        if not errors:
            calon_act = buat_aktivitas(data)
            pesan_siklus = cek_siklus_setelah_perubahan(activities, calon_act, edit_id=activity_id)
            if pesan_siklus:
                errors.append(pesan_siklus)

        if errors:
            for err in errors:
                flash(err, 'error')
            return render_template('activity_edit.html', title=f"Edit Aktivitas {activity_id}",
                                   activity=data, all_activities=activities)

        updated = buat_aktivitas(data)
        for idx, item in enumerate(activities):
            if item['id'] == activity_id:
                activities[idx] = updated
                break
        proyek['activities'] = activities

        try:
            simpan_proyek(proyek, data_dir=DATA_DIR)
            flash(f"Aktivitas '{activity_id}' berhasil diperbarui.", "success")
            return redirect(url_for('activities'))
        except Exception as e:
            flash(f"Gagal memperbarui aktivitas: {e}", "error")

    return render_template('activity_edit.html', title=f"Edit Aktivitas {activity_id}",
                           activity=act_target, all_activities=activities)


@app.route('/activities/<activity_id>/delete', methods=['POST'])
def delete_activity(activity_id):
    """Hapus satu aktivitas dan bersihkan referensinya."""
    proyek = get_proyek_aktif()
    if not proyek:
        flash("Silakan pilih proyek aktif terlebih dahulu.", "warning")
        return redirect(url_for('projects'))

    activities = proyek.get('activities', [])
    act_target = next((a for a in activities if a['id'] == activity_id), None)
    if not act_target:
        flash(f"Aktivitas '{activity_id}' tidak ditemukan.", "error")
        return redirect(url_for('activities'))

    activities = [a for a in activities if a['id'] != activity_id]
    terpengaruh = hapus_referensi_predecessor(activities, activity_id)
    proyek['activities'] = activities

    try:
        simpan_proyek(proyek, data_dir=DATA_DIR)
        pesan = f"Aktivitas '{activity_id}' berhasil dihapus."
        if terpengaruh:
            pesan += f" Referensi pada aktivitas ({', '.join(terpengaruh)}) telah dibersihkan secara otomatis."
        flash(pesan, "success")
    except Exception as e:
        flash(f"Gagal menghapus aktivitas: {e}", "error")

    return redirect(url_for('activities'))


# ============================================================
# 4. Halaman Analisis CPM, PERT, dan Jaringan Proyek AON
# ============================================================

@app.route('/cpm')
def cpm_page():
    """Halaman Analisis CPM: Forward/Backward Pass, Slack, Jalur Kritis."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        return render_template('cpm.html', title='Analisis CPM', cpm_data=None)

    activities = proyek.get('activities', [])
    try:
        hasil = hitung_cpm(activities)
        tabel = format_hasil_cpm(activities, hasil)
        # Sertakan daftar predecessor pada setiap baris tabel
        act_map = {act['id']: act.get('predecessors', []) for act in activities}
        for row in tabel:
            row['predecessors'] = act_map.get(row['id'], [])

        jalur_formatted = format_jalur_kritis(hasil['jalur_kritis'], hasil['durasi_proyek'])

        cpm_data = {
            'durasi_proyek': hasil['durasi_proyek'],
            'aktivitas_kritis': hasil['aktivitas_kritis'],
            'jalur_kritis': hasil['jalur_kritis'],
            'jalur_kritis_formatted': jalur_formatted,
            'tabel': tabel,
        }
        return render_template('cpm.html', title='Analisis CPM', cpm_data=cpm_data)
    except Exception as e:
        flash(f"Gagal melakukan analisis CPM: {e}", "error")
        return render_template('cpm.html', title='Analisis CPM', cpm_data=None)


@app.route('/pert')
def pert_page():
    """Halaman Analisis PERT: TE, Varians, Z, Probabilitas, Perbandingan Jalur."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        return render_template('pert.html', title='Analisis PERT', pert_data=None, current_target=0)

    activities = proyek.get('activities', [])

    # Target penyelesaian dinamis dari query parameter atau bawaan proyek
    raw_target = request.args.get('target')
    if raw_target:
        try:
            target_val = float(raw_target)
        except ValueError:
            target_val = float(proyek['project'].get('target', 0))
    else:
        target_val = float(proyek['project'].get('target', 0))

    try:
        hasil_pert = analisis_pert(activities, target=target_val)
        time_unit = proyek['project'].get('time_unit', 'hari')
        fig_kurva = buat_kurva_pert_figure(hasil_pert, time_unit=time_unit)
        kurva_html = render_kurva_pert_html_div(fig_kurva)
        return render_template('pert.html', title='Analisis PERT',
                               pert_data=hasil_pert, current_target=target_val,
                               kurva_html=kurva_html)
    except Exception as e:
        flash(f"Gagal melakukan analisis PERT: {e}", "error")
        return render_template('pert.html', title='Analisis PERT', pert_data=None, current_target=target_val)


@app.route('/network')
def network_page():
    """Halaman Diagram Jaringan Proyek AON interaktif dengan Plotly."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        return render_template('network.html', title='Jaringan Proyek (AON)', has_activities=False)

    activities = proyek.get('activities', [])
    try:
        plot_html = buat_diagram_aon(activities)
        return render_template('network.html', title='Jaringan Proyek (AON)',
                               has_activities=True, plot_html=plot_html)
    except Exception as e:
        flash(f"Gagal membangun diagram jaringan AON: {e}", "error")
        return render_template('network.html', title='Jaringan Proyek (AON)', has_activities=False)


@app.route('/network/export')
def export_network():
    """Ekspor diagram jaringan AON ke format HTML, PNG, atau SVG."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        flash("Tidak ada data aktivitas untuk diekspor.", "warning")
        return redirect(url_for('network_page'))

    fmt = request.args.get('format', 'png').lower()
    activities = proyek.get('activities', [])
    proj_id = proyek['project'].get('id', 'proyek')
    proj_name = proyek['project'].get('name', 'Proyek')

    try:
        hasil = hitung_cpm(activities)
        fig = buat_diagram_aon_figure(activities, hasil_cpm=hasil)
        if fig is None:
            raise ValueError("Diagram jaringan tidak dapat dibangun.")

        if fmt == 'html':
            html_content = ekspor_network_html_standalone(fig, project_name=proj_name)
            return Response(
                html_content,
                mimetype='text/html',
                headers={'Content-Disposition': f'attachment; filename=network_{proj_id}.html'}
            )
        if fmt == 'svg':
            svg_bytes = ekspor_network_svg_bytes(fig)
            return send_file(
                io.BytesIO(svg_bytes),
                mimetype='image/svg+xml',
                as_attachment=True,
                download_name=f'network_{proj_id}.svg'
            )

        if fmt != 'png':
            flash("Format ekspor jaringan tidak didukung.", "warning")
            return redirect(url_for('network_page'))

        png_bytes = ekspor_network_png_bytes(fig)
        return send_file(
            io.BytesIO(png_bytes),
            mimetype='image/png',
            as_attachment=True,
            download_name=f'network_{proj_id}.png'
        )
    except Exception as e:
        flash(f"Gagal mengekspor diagram jaringan: {e}", "error")
        return redirect(url_for('network_page'))


@app.route('/gantt')
def gantt_page():
    """Halaman Gantt Chart interaktif (ES–EF dan LS–LF)."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        return render_template('gantt.html', title='Gantt Chart', has_activities=False)

    activities = proyek.get('activities', [])
    try:
        hasil = hitung_cpm(activities)
        time_unit = proyek['project'].get('time_unit', 'hari')
        fig_es = buat_gantt_figure(activities, hasil_cpm=hasil, time_unit=time_unit, mode='early')
        fig_ls = buat_gantt_figure(activities, hasil_cpm=hasil, time_unit=time_unit, mode='late')
        plot_html = render_gantt_html_div(fig_es)
        plot_ls_html = render_gantt_html_div(fig_ls)

        total_kritis = len(hasil['aktivitas_kritis'])
        total_non_kritis = len(activities) - total_kritis

        return render_template(
            'gantt.html',
            title='Gantt Chart',
            has_activities=True,
            plot_html=plot_html,
            plot_ls_html=plot_ls_html,
            durasi_proyek=hasil['durasi_proyek'],
            total_kritis=total_kritis,
            total_non_kritis=total_non_kritis,
            total_aktivitas=len(activities)
        )
    except Exception as e:
        flash(f"Gagal membangun Gantt Chart: {e}", "error")
        return render_template('gantt.html', title='Gantt Chart', has_activities=False)


@app.route('/gantt/export')
def export_gantt():
    """Ekspor Gantt Chart (ES–EF atau LS–LF) ke format PNG atau HTML mandiri."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        flash("Tidak ada data aktivitas untuk diekspor.", "warning")
        return redirect(url_for('gantt_page'))

    fmt = request.args.get('format', 'png').lower()
    mode = request.args.get('mode', 'early').lower()
    if mode not in ('early', 'late'):
        mode = 'early'

    activities = proyek.get('activities', [])
    proj_id = proyek['project'].get('id', 'proyek')
    proj_name = proyek['project'].get('name', 'Proyek')
    time_unit = proyek['project'].get('time_unit', 'hari')
    file_prefix = f'gantt_lslf_{proj_id}' if mode == 'late' else f'gantt_{proj_id}'

    try:
        hasil = hitung_cpm(activities)
        fig = buat_gantt_figure(activities, hasil_cpm=hasil, time_unit=time_unit, mode=mode)

        if fmt == 'html':
            html_content = ekspor_gantt_html_standalone(fig, project_name=proj_name)
            return Response(
                html_content,
                mimetype='text/html',
                headers={'Content-Disposition': f'attachment; filename={file_prefix}.html'}
            )
        else:  # default 'png'
            png_bytes = ekspor_gantt_png_bytes(fig)
            return send_file(
                io.BytesIO(png_bytes),
                mimetype='image/png',
                as_attachment=True,
                download_name=f'{file_prefix}.png'
            )
    except Exception as e:
        flash(f"Gagal mengekspor Gantt Chart: {e}", "error")
        return redirect(url_for('gantt_page'))


def _parse_changes_from_form(form):
    aids = form.getlist('change_activity')
    modes = form.getlist('change_mode')
    amounts = form.getlist('change_amount')
    if modes:
        changes = []
        for aid, mode, amount in zip(aids, modes, amounts):
            if str(amount).strip() == '':
                continue
            changes.append({'activity_id': aid, 'mode': mode, 'amount': amount})
        return changes

    fields = form.getlist('change_field')
    news = form.getlist('change_new')
    changes = []
    for aid, field, new in zip(aids, fields, news):
        if str(new).strip() == '':
            continue
        changes.append({'activity_id': aid, 'field': field, 'new': new})
    return changes


def _simpan_dan_flash(proyek, pesan, kategori='success'):
    simpan_proyek(proyek, data_dir=DATA_DIR)
    flash(pesan, kategori)


# ============================================================
# 7. Simulasi dan Perbandingan
# ============================================================

@app.route('/simulation', methods=['GET', 'POST'])
def simulation_page():
    """Daftar skenario, form buat skenario, dan analisis sensitivitas."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        return render_template(
            'simulation.html', title='Simulasi Skenario', has_activities=False
        )

    activities = proyek['activities']
    form_data = None
    if request.method == 'POST':
        changes = _parse_changes_from_form(request.form)
        data = {
            'id': id_skenario_berikutnya(proyek.get('scenarios') or []),
            'name': request.form.get('name', ''),
            'type': request.form.get('type', 'custom'),
            'changes': changes,
        }
        errors = validasi_skenario(data, activities)
        if errors:
            for err in errors:
                flash(err, 'error')
            form_data = data
        else:
            skenario = buat_skenario(data, activities)
            proyek.setdefault('scenarios', []).append(skenario)
            try:
                _simpan_dan_flash(proyek, f"Skenario '{skenario['name']}' berhasil disimpan.")
                return redirect(url_for('simulation_compare', scenario_id=skenario['id']))
            except Exception as e:
                flash(f"Gagal menyimpan skenario: {e}", 'error')
                form_data = data

    return _render_simulasi(proyek, selected_id=None, form_data=form_data)


@app.route('/simulation/<scenario_id>', methods=['GET', 'PUT'])
@app.route('/simulation/<scenario_id>/compare', methods=['GET'])
def simulation_compare(scenario_id):
    """Perbandingan jadwal awal vs skenario."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        return render_template(
            'simulation.html', title='Simulasi Skenario', has_activities=False
        )
    return _render_simulasi(proyek, selected_id=scenario_id)


@app.route('/simulation/<scenario_id>/duplicate', methods=['POST'])
def simulation_duplicate(scenario_id):
    proyek = get_proyek_aktif()
    if not proyek:
        return redirect(url_for('simulation_page'))
    scenarios = proyek.get('scenarios') or []
    sumber = next((s for s in scenarios if s.get('id') == scenario_id), None)
    if not sumber:
        flash(f"Skenario {scenario_id} tidak ditemukan.", 'error')
        return redirect(url_for('simulation_page'))
    baru = duplikasi_skenario(sumber, id_skenario_berikutnya(scenarios))
    scenarios.append(baru)
    proyek['scenarios'] = scenarios
    _simpan_dan_flash(proyek, f"Skenario diduplikasi sebagai {baru['id']}.")
    return redirect(url_for('simulation_compare', scenario_id=baru['id']))


@app.route('/simulation/<scenario_id>/delete', methods=['POST', 'DELETE'])
def simulation_delete(scenario_id):
    proyek = get_proyek_aktif()
    if not proyek:
        return redirect(url_for('simulation_page'))
    sebelum = len(proyek.get('scenarios') or [])
    proyek['scenarios'] = [s for s in proyek.get('scenarios') or [] if s.get('id') != scenario_id]
    if len(proyek['scenarios']) == sebelum:
        flash(f"Skenario {scenario_id} tidak ditemukan.", 'error')
    else:
        _simpan_dan_flash(proyek, f"Skenario {scenario_id} dihapus.")
    return redirect(url_for('simulation_page'))


def _render_simulasi(proyek, selected_id, form_data=None):
    activities = proyek.get('activities') or []
    time_unit = proyek['project'].get('time_unit', 'hari')
    target = float(proyek['project'].get('target', 0) or 0)
    cpm_awal = hitung_cpm(activities)
    sensitivitas = analisis_sensitivitas(activities)
    selected = None
    perbandingan = None
    gantt_awal_html = None
    gantt_skenario_html = None
    gantt_awal_ls_html = None
    gantt_skenario_ls_html = None
    hasil_skenario = None

    if selected_id:
        selected = next(
            (s for s in proyek.get('scenarios') or [] if s.get('id') == selected_id),
            None,
        )
        if not selected:
            flash(f"Skenario {selected_id} tidak ditemukan.", 'error')
        else:
            errors = validasi_skenario(selected, activities)
            if errors:
                for error in errors:
                    flash(f"Skenario '{selected['name']}' tidak valid: {error}", 'error')
            else:
                try:
                    hasil_skenario = hitung_skenario(activities, selected, target=target)
                    perbandingan = bandingkan_jadwal(
                        activities, cpm_awal, hasil_skenario['cpm'], time_unit=time_unit
                    )
                    fig_awal = buat_gantt_figure(
                        activities, hasil_cpm=cpm_awal, time_unit=time_unit, mode='early'
                    )
                    fig_baru = buat_gantt_figure(
                        hasil_skenario['activities'],
                        hasil_cpm=hasil_skenario['cpm'],
                        time_unit=time_unit,
                        mode='early',
                    )
                    fig_awal_ls = buat_gantt_figure(
                        activities, hasil_cpm=cpm_awal, time_unit=time_unit, mode='late'
                    )
                    fig_baru_ls = buat_gantt_figure(
                        hasil_skenario['activities'],
                        hasil_cpm=hasil_skenario['cpm'],
                        time_unit=time_unit,
                        mode='late',
                    )
                    gantt_awal_html = render_gantt_html_div(fig_awal)
                    gantt_skenario_html = render_gantt_html_div(fig_baru)
                    gantt_awal_ls_html = render_gantt_html_div(fig_awal_ls)
                    gantt_skenario_ls_html = render_gantt_html_div(fig_baru_ls)
                except Exception as e:
                    flash(f"Gagal menghitung skenario: {e}", 'error')

    return render_template(
        'simulation.html',
        title='Simulasi Skenario',
        has_activities=True,
        activities=activities,
        scenarios=proyek.get('scenarios') or [],
        tipe_skenario=TIPE_SKENARIO,
        tipe_skenario_form=TIPE_SKENARIO_FORM,
        mode_perubahan=MODE_PERUBAHAN,
        format_perubahan=format_perubahan,
        cpm_awal=cpm_awal,
        sensitivitas=sensitivitas,
        selected=selected,
        perbandingan=perbandingan,
        hasil_skenario=hasil_skenario,
        gantt_awal_html=gantt_awal_html,
        gantt_skenario_html=gantt_skenario_html,
        gantt_awal_ls_html=gantt_awal_ls_html,
        gantt_skenario_ls_html=gantt_skenario_ls_html,
        form_data=form_data,
    )


# ============================================================
# 8. Laporan PDF dan Excel
# ============================================================

@app.route('/report', methods=['GET', 'POST'])
def report_page():
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        return render_template('report.html', title='Laporan', has_activities=False)

    notes = proyek.get('report_notes') or {'conclusion': '', 'recommendation': ''}
    scenarios = proyek.get('scenarios') or []
    selected_ids = [s['id'] for s in scenarios]

    if request.method == 'POST':
        notes = {
            'conclusion': request.form.get('conclusion', ''),
            'recommendation': request.form.get('recommendation', ''),
        }
        proyek['report_notes'] = notes
        selected_ids = request.form.getlist('scenario_ids')
        action = request.form.get('action', 'save')
        try:
            simpan_proyek(proyek, data_dir=DATA_DIR)
        except Exception as e:
            flash(f"Gagal menyimpan catatan laporan: {e}", 'error')
            action = 'save'

        if action in ('pdf', 'xlsx'):
            try:
                payload = kumpulkan_data_laporan(proyek, scenario_ids=selected_ids, include_gantt=True)
                proj_id = proyek['project']['id']
                if action == 'pdf':
                    data = buat_pdf_bytes(payload)
                    return send_file(
                        io.BytesIO(data),
                        mimetype='application/pdf',
                        as_attachment=True,
                        download_name=f'laporan_{proj_id}.pdf',
                    )
                data = buat_xlsx_bytes(payload)
                return send_file(
                    io.BytesIO(data),
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    as_attachment=True,
                    download_name=f'laporan_{proj_id}.xlsx',
                )
            except Exception as e:
                flash(f"Gagal mengekspor laporan: {e}", 'error')
        else:
            flash("Catatan kesimpulan dan rekomendasi disimpan.", 'success')

    preview = kumpulkan_data_laporan(proyek, scenario_ids=selected_ids, include_gantt=False)
    return render_template(
        'report.html',
        title='Laporan',
        has_activities=True,
        notes=notes,
        scenarios=scenarios,
        selected_ids=selected_ids,
        preview=preview,
    )


@app.route('/report/export')
def report_export():
    """Ekspor GET /report/export?format=pdf|xlsx."""
    proyek = get_proyek_aktif()
    if not proyek or not proyek.get('activities'):
        flash("Tidak ada data untuk diekspor.", "warning")
        return redirect(url_for('report_page'))
    fmt = request.args.get('format', 'pdf').lower()
    ids = request.args.getlist('scenario_ids')
    try:
        payload = kumpulkan_data_laporan(proyek, scenario_ids=ids or None, include_gantt=True)
        proj_id = proyek['project']['id']
        if fmt == 'xlsx':
            data = buat_xlsx_bytes(payload)
            return send_file(
                io.BytesIO(data),
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                as_attachment=True,
                download_name=f'laporan_{proj_id}.xlsx',
            )
        data = buat_pdf_bytes(payload)
        return send_file(
            io.BytesIO(data),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'laporan_{proj_id}.pdf',
        )
    except Exception as e:
        flash(f"Gagal mengekspor laporan: {e}", "error")
        return redirect(url_for('report_page'))


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)




    
