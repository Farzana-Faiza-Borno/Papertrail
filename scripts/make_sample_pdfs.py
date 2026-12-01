"""Create 3 SYNTHETIC (fictional) sample papers in samples/ for demos and tests."""
from pathlib import Path

from fpdf import FPDF

OUT = Path(__file__).resolve().parent.parent / "samples"

PAPERS = {
    "sample_hcv_xai.pdf": {
        "header": "Journal of Biomedical Informatics, Vol. 12, 2024",
        "title": "Explainable Machine Learning for Hepatitis C Prediction Using Routine Blood Tests",
        "authors": "A. Rahman, B. Karim and C. Das",
        "abstract": "Early detection of hepatitis C virus (HCV) infection reduces liver damage. We propose an explainable machine learning framework that predicts HCV status from routine blood tests. We evaluate random forest, XGBoost and logistic regression models on a public dataset. The best model achieved 97.2% accuracy and an AUC of 0.99. SHAP values show that ALT and AST levels drive most predictions.",
        "keywords": "hepatitis c, hcv, explainable ai, shap, machine learning",
        "intro": "Hepatitis C is a major cause of chronic liver disease worldwide. Many patients are diagnosed late because confirmatory tests are expensive. Machine learning on routine blood tests can support early screening. However, clinicians hesitate to trust black-box models. Explainable AI methods such as SHAP can make predictions transparent.",
        "related": "Earlier studies used neural networks and support vector machines for HCV classification.",
        "method": "We preprocessed the dataset, balanced classes with SMOTE and trained three classifiers with five-fold cross validation.",
        "conclusion": "We presented an explainable framework for HCV prediction that reached 97.2% accuracy. SHAP analysis gave clinically meaningful explanations. A limitation of this study is the small dataset from a single source, so generalization is not guaranteed. In future work we plan to validate the model on multi-center hospital data and add deep learning models.",
    },
    "sample_tb_cnn.pdf": {
        "header": "Proceedings of the International Conference on Computer Vision Applications (ICCVA 2023)",
        "title": "Deep Learning for Tuberculosis Detection in Chest X-ray Images",
        "authors": "D. Hossain and E. Ahmed",
        "abstract": "Tuberculosis (TB) remains a leading infectious disease. This paper presents a convolutional neural network (CNN) approach for detecting tuberculosis in chest X-ray images. We train on 4,200 images and apply data augmentation. The proposed model achieves 94.1% accuracy and 0.95 sensitivity. Grad-CAM heatmaps highlight the infected lung regions.",
        "keywords": "tuberculosis, chest x-ray, cnn, computer vision",
        "intro": "Chest radiography is the first-line screening tool for tuberculosis in low-resource regions. Radiologists are scarce, so automated computer vision systems can help. Convolutional networks have shown strong results in medical image classification.",
        "related": "Transfer learning with ResNet and DenseNet is common in related work.",
        "method": "Images were resized to 224 by 224 pixels and augmented with rotation and flipping.",
        "conclusion": "This work showed that a CNN can detect tuberculosis from chest X-rays with 94.1% accuracy. The study is limited to one public dataset and does not include patients with other lung diseases. Future work will test vision transformers and external validation sets.",
    },
    "sample_blockchain.pdf": {
        "header": "IEEE Transactions on Supply Chain Systems, Vol. 8, 2022",
        "title": "A Survey of Blockchain Consensus Protocols for Supply Chains",
        "authors": "F. Islam and G. Chowdhury",
        "abstract": "Supply chains need trustworthy records. This survey reviews blockchain consensus protocols used in supply chain platforms. We compare proof of work, proof of stake and practical Byzantine fault tolerance in terms of throughput and energy use. Results indicate that permissioned protocols give the highest throughput.",
        "keywords": "blockchain, consensus protocol, supply chain",
        "intro": "Supply chains involve many organizations that do not fully trust each other. A shared ledger can provide a single version of the truth. Consensus protocols decide how new blocks are agreed upon.",
        "related": "Previous surveys focused on cryptocurrencies rather than logistics.",
        "method": "We reviewed 60 papers published between 2016 and 2022.",
        "conclusion": "We surveyed consensus protocols for supply chains and found permissioned designs most suitable. This survey is limited to English-language papers. Future work should evaluate protocols in real deployments.",
    },
}


def build(name: str, p: dict) -> None:
    pdf = FPDF()
    pdf.set_margins(20, 20, 20)
    pdf.add_page()
    def para(text, size=10, style="", gap=3):
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, 5, text, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(gap)
    para(p["header"], 8)
    para(p["title"], 15, "B", 2)
    para(p["authors"], 10, "", 5)
    para("Abstract-" + p["abstract"])
    para("Keywords: " + p["keywords"], 10, "I", 5)
    para("I. INTRODUCTION", 11, "B", 1)
    para(p["intro"])
    para("II. RELATED WORK", 11, "B", 1)
    para(p["related"])
    para("III. METHODOLOGY", 11, "B", 1)
    para(p["method"])
    para("IV. CONCLUSION AND FUTURE WORK", 11, "B", 1)
    para(p["conclusion"])
    para("REFERENCES", 11, "B", 1)
    para("[1] A. Author, Some Earlier Paper, 2019.\n[2] B. Writer, Another Paper, 2020.")
    pdf.set_title(" ")
    pdf.output(str(OUT / name))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for fname, paper in PAPERS.items():
        build(fname, paper)
        print("wrote", OUT / fname)
