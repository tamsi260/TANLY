#pragma once

#include "edof/hal/hardware_interfaces.hpp"

#include <memory>
#include <string>

namespace edof {

// Production STM32F103C8T6 (BluePill + CH340N) 7-channel LED controller driver.
// Implements the exact ASCII serial protocol from TANLY/09_七色光源控制程序/ (115200 8N1):
//   - PING -> OK PONG LEDCTL 1.0
//   - ON <ch 1..7> <ma> (enforces 300 mA thermal limit for 12V direct-drive PCB2)
//   - OFF
//   - SEQ <hz10> <mask> <m1>..<m7>
//   - STATUS
class SerialLedController : public ILedController {
public:
    explicit SerialLedController(std::string port_name = "COM3", int baud_rate = 115200);
    ~SerialLedController() override;

    void setPortName(const std::string& port_name);
    std::string portName() const;

    bool connect() override;
    void disconnect() override;
    bool isConnected() const override;

    bool setActiveChannel(int channel_index, float current_ma = 280.0f) override;
    bool allOff() override;
    bool armHardwareSequence(const std::array<float, kNumChannels>& exposure_ms) override;

    // Protocol helpers for UI diagnostics & firmware status query
    bool ping(std::string* response_out = nullptr);
    bool queryStatus(std::string* response_out = nullptr);
    bool sendRawCommand(const std::string& cmd, std::string* response_out = nullptr);

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

} // namespace edof
