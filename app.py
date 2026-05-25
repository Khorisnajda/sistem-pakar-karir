from flask import Flask, render_template, request
import pandas as pd

app = Flask(__name__)

try:
    df = pd.read_excel('dataset.xlsx')
except:
    df = pd.read_csv('dataset.xlsx - Sheet1.csv')

df.columns = df.columns.str.strip()

def get_col_name(keyword):
    for col in df.columns:
        if keyword.lower() in col.lower():
            return col
    return None

col_edu = get_col_name('education')
col_spec = get_col_name('specialization')
col_skill = get_col_name('skill')
col_cert = get_col_name('certific')
col_career = get_col_name('career')

df = df.fillna('None')

for col in df.columns:
    if df[col].dtype == 'object':
        df[col] = df[col].astype(str).str.strip()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/form')
def form():
    list_edu = sorted(df[col_edu].unique().tolist()) if col_edu else []
    list_spec = sorted(df[col_spec].unique().tolist()) if col_spec else []
    list_cert = sorted(df[col_cert].unique().tolist()) if col_cert else ['Tidak Ada']

    list_skills = []
    if col_skill:
        raw_skills = df[col_skill].dropna().astype(str).tolist()
        split_skills = []
        for item in raw_skills:
            split_skills.extend([s.strip() for s in item.split(',') if s.strip() != 'None' and s.strip() != ''])
        list_skills = sorted(list(set(split_skills)))
    
    return render_template('form.html', 
                           list_edu=list_edu, 
                           list_spec=list_spec, 
                           list_skills=list_skills, 
                           list_cert=list_cert)

@app.route('/rekomendasi', methods=['POST'])
def rekomendasi():
    edu_user = request.form.get('education')
    spec_user = request.form.get('specialization')
    skill_user = request.form.get('skills')
    cert_user = request.form.get('certification')

    if not col_career:
        return "Error Server: Kolom Rekomendasi Karir tidak ditemukan di dataset!", 500

    all_careers = df[col_career].unique().tolist()
    career_scores = {}

    def calc_individual_cf(column_name, user_input, target_career):
        if not column_name or not user_input or user_input == 'None' or user_input == 'Tidak Ada':
            return 0
            
        if column_name == col_skill:
            kondisi_input = df[column_name].astype(str).str.contains(user_input, case=False, na=False, regex=False)
        else:
            kondisi_input = df[column_name] == user_input
            
        total_input = len(df[kondisi_input])
        if total_input == 0:
            return 0
            
        match_career = len(df[kondisi_input & (df[col_career] == target_career)])
        return match_career / total_input

    for career in all_careers:
        cf_elements = []

        cf_elements.append(calc_individual_cf(col_edu, edu_user, career))
        cf_elements.append(calc_individual_cf(col_spec, spec_user, career))
        cf_elements.append(calc_individual_cf(col_skill, skill_user, career))
        cf_elements.append(calc_individual_cf(col_cert, cert_user, career))

        cf_combined = 0
        for cf in cf_elements:
            if cf > 0:
                if cf_combined == 0:
                    cf_combined = cf
                else:
                    cf_combined = cf_combined + cf * (1 - cf_combined)
        
        career_scores[career] = cf_combined

    best_career = max(career_scores, key=career_scores.get) if career_scores else "Tidak ada rekomendasi"
    highest_cf = career_scores.get(best_career, 0)
    persentase_cf = round(highest_cf * 100, 2)

    user_inputs = {
        'Pendidikan Terakhir': edu_user,
        'Bidang Spesialisasi': spec_user,
        'Keahlian Utama': skill_user,
        'Sertifikasi': cert_user if cert_user != 'None' else 'Tidak Ada'
    }

    return render_template('result.html', hasil=best_career, cf=persentase_cf, inputs=user_inputs)

@app.route('/careers')
def careers():
    data_karir = df.head(100).to_dict(orient='records')
    
    return render_template('careers.html', 
                           data_karir=data_karir, 
                           col_edu=col_edu, 
                           col_spec=col_spec, 
                           col_skill=col_skill, 
                           col_cert=col_cert, 
                           col_career=col_career)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/profile')
def profile():
    return render_template('profile.html')

if __name__ == '__main__':
    app.run(debug=True)