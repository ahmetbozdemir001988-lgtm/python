#nullable enable

namespace FadeOrnek;

partial class Form1
{
    private System.ComponentModel.IContainer? components = null;
    private Label lblBaslik = null!;
    private Button btnKapat = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null)
        {
            components.Dispose();
        }
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        components = new System.ComponentModel.Container();

        lblBaslik = new Label();
        btnKapat = new Button();
        SuspendLayout();
        //
        // lblBaslik
        //
        lblBaslik.Dock = DockStyle.Fill;
        lblBaslik.Font = new Font("Segoe UI", 16F, FontStyle.Bold);
        lblBaslik.Location = new Point(0, 0);
        lblBaslik.Name = "lblBaslik";
        lblBaslik.Size = new Size(420, 160);
        lblBaslik.TabIndex = 0;
        lblBaslik.Text = "Saydamdan görünüre animasyonlu geçiş";
        lblBaslik.TextAlign = ContentAlignment.MiddleCenter;
        //
        // btnKapat
        //
        btnKapat.Anchor = AnchorStyles.Bottom;
        btnKapat.Location = new Point(160, 115);
        btnKapat.Name = "btnKapat";
        btnKapat.Size = new Size(100, 32);
        btnKapat.TabIndex = 1;
        btnKapat.Text = "Kapat";
        btnKapat.UseVisualStyleBackColor = true;
        btnKapat.Click += BtnKapat_Click;
        //
        // Form1
        //
        AutoScaleDimensions = new SizeF(7F, 15F);
        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(420, 160);
        Controls.Add(btnKapat);
        Controls.Add(lblBaslik);
        Name = "Form1";
        StartPosition = FormStartPosition.CenterScreen;
        Text = "Fade Örneği";
        ResumeLayout(false);
    }
}
