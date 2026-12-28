# Order-to-plant allocation

Data: Kalganova & Dzalbs, Supply Chain Logistics Problem Dataset, DOI 10.17633/rd.brunel.7558679 (CC BY 4.0).
Download the .xlsx from https://brunel.figshare.com/articles/dataset/Supply_Chain_Logistics_Problem_Dataset/7558679

    pip install -r requirements.txt
    python main.py Supply_chain_logisitcs_problem.xlsx results

Outputs (CSV tables and PNG charts) are written to `results/`. Random seeds are fixed (0-19).
Which of several equal-cost allocations is returned can differ between solver versions.
