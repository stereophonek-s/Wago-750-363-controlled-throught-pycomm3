# Wago 750-363 Control via pycomm3

A Python-based GUI application for controlling the Wago 750-363 PLC (Programmable Logic Controller) through your PC using the pycomm3 library.

## 📋 Overview

This project provides an intuitive graphical user interface (GUI) to communicate with and control Wago 750-363 industrial controllers. It leverages the `pycomm3` library for reliable Ethernet/IP communication with the PLC.

## ✨ Features

- **GUI Interface** - User-friendly graphical interface for easy interaction with the Wago 750-363
- **Ethernet/IP Communication** - Robust communication protocol via pycomm3
- **Real-time Monitoring** - Monitor PLC inputs, outputs, and internal states
- **Control Commands** - Send control commands and read data from the controller
- **Python-based** - Built entirely in Python for cross-platform compatibility

## 🔧 Requirements

- Python 3.7 or higher
- `pycomm3` library
- Additional GUI dependencies (tkinter or PyQt - specify based on your implementation)

## 📦 Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/stereophonek-s/Wago-750-363-controlled-throught-pycomm3.git
   cd Wago-750-363-controlled-throught-pycomm3
   ```

2. **Install required packages:**
   ```bash
   pip install -r requirements.txt
   ```

   Or install pycomm3 manually:
   ```bash
   pip install pycomm3
   ```

3. **Run the application:**
   ```bash
   python main.py
   ```

## 🚀 Usage

1. **Launch the application** by running the main script
2. **Configure the connection settings:**
   - Enter the IP address of your Wago 750-363 controller
   - Set the appropriate port (typically 44818 for Ethernet/IP)
3. **Connect** to the controller
4. **Monitor and control** the PLC through the GUI interface

## 🔌 Hardware Requirements

- Wago 750-363 PLC controller
- Ethernet connection between PC and Wago controller
- Network configuration allowing communication on port 44818 (default Ethernet/IP port)

## 📚 Documentation

For more information about pycomm3, visit: [pycomm3 GitHub Repository](https://github.com/ottowayi/pycomm3)

For Wago 750-363 specifications, refer to the official Wago documentation.

## 🤝 Contributing

Contributions are welcome! Feel free to:
- Report issues
- Suggest improvements
- Submit pull requests

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Safety Notice

This application communicates with industrial control equipment. Ensure:
- Proper authorization before controlling any equipment
- All safety protocols are followed
- Testing is performed in a safe environment first
- Emergency stops are available and functional

## 💬 Support

If you encounter any issues or have questions, please open an issue on the GitHub repository.

---

**Author:** stereophonek-s  
**Created:** 2026  
**Status:** Active Development
