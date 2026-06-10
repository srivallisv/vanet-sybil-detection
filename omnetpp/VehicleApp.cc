//
// VehicleApp.cc - Vehicle Application Implementation
// VANET Sybil Attack Detection using VDF and Spatial Scoring
//

#include "VehicleApp.h"
#include "veins/modules/mobility/traci/TraCIMobilityAccess.h"
#include "veins/base/utils/Coord.h"

using namespace omnetpp;

namespace vanet {

Define_Module(VehicleApp);

void VehicleApp::initialize(int stage)
{
    veins::DemoBaseApplLayer::initialize(stage);

    if (stage == 0) {
        // Initialize state
        puzzleReceived = false;
        puzzlesSolved = 0;
        messagesReceived = 0;
        currentNonce = 0;
        delayParameter = 5;
        commRange = 300.0;
        mobility = nullptr;
        lastPosition = veins::Coord(0, 0, 0);
        lastPositionTime = simTime();

        // Initialize timers
        beaconTimer = new cMessage("beaconTimer");
        vdfSolveTimer = new cMessage("vdfSolveTimer");
    }

    if (stage == 1) {
        // Get mobility module from parent (Car compound module)
        mobility = veins::TraCIMobilityAccess().get(getParentModule());
        if (mobility) {
            vehicleId = mobility->getExternalId();
        } else {
            vehicleId = "Vehicle_" + std::to_string(getParentModule()->getIndex());
            EV_WARN << "Could not get TraCIMobility, using fallback ID: " << vehicleId << std::endl;
        }

        // Generate a certificate ID (simulated)
        certId = "CERT_" + vehicleId;
        rsuId = "RSU1";

        EV_INFO << "[VehicleApp] Initialized vehicle: " << vehicleId
                << " certId: " << certId << std::endl;

        // Schedule first beacon after a small random delay to avoid collisions
        scheduleAt(simTime() + uniform(0.5, 2.0), beaconTimer);
    }
}

void VehicleApp::finish()
{
    // Record statistics
    recordScalar("puzzlesSolved", puzzlesSolved);
    recordScalar("messagesReceived", messagesReceived);

    // Cancel and delete timers
    cancelAndDelete(beaconTimer);
    cancelAndDelete(vdfSolveTimer);

    veins::DemoBaseApplLayer::finish();
}

void VehicleApp::handleSelfMsg(cMessage* msg)
{
    if (msg == beaconTimer) {
        // Send vehicle beacon (registration) to RSU
        if (mobility) {
            veins::Coord pos = mobility->getPositionAt(simTime());
            double speed = mobility->getSpeed();

            VehicleBeacon* beacon = new VehicleBeacon("VehicleBeacon");
            beacon->setVehicleId(vehicleId.c_str());
            beacon->setCertId(certId.c_str());
            beacon->setPosX(pos.x);
            beacon->setPosY(pos.y);
            beacon->setSpeed(speed);
            beacon->setTimestamp(simTime());
            beacon->setIsEncrypted(false);

            // Encrypt and send to RSU
            beacon->setIsEncrypted(true);
            EV_INFO << "[VehicleApp] " << vehicleId
                    << " sending beacon to RSU. Pos=(" << pos.x << "," << pos.y
                    << ") Speed=" << speed << std::endl;

            sendToRSU(beacon);

            // Reschedule beacon every 10 seconds
            scheduleAt(simTime() + 10.0, beaconTimer);
        }
    }
    else if (msg == vdfSolveTimer) {
        // Solve the VDF puzzle
        if (puzzleReceived && mobility) {
            simtime_t solveStartTime = simTime();

            // Step 1: Compute challenge hash
            // x = SHA256(Fog_ID || Timestamp || Nonce || Vehicle_ID || t)
            std::stringstream inputStream;
            inputStream << currentFogId
                        << challengeTimestamp.dbl()
                        << currentNonce
                        << vehicleId
                        << delayParameter;
            std::string challengeInput = inputStream.str();
            std::string challengeHash = computeSHA256(challengeInput);

            EV_INFO << "[VehicleApp] " << vehicleId
                    << " computing VDF. Input: " << challengeInput
                    << " Hash: " << challengeHash << std::endl;

            // Step 2: Solve VDF y = x^t mod N
            int N = 1009;
            long vdfResult = computeVDF(challengeHash, delayParameter, N);

            // Measure response time (simulated computation delay)
            double responseTime = (simTime() - solveStartTime).dbl();

            // Step 3: Get current position and speed
            veins::Coord pos = mobility->getPositionAt(simTime());
            double speed = mobility->getSpeed();

            // Step 4: Create and send VDF response
            VDFResponseMessage* response = new VDFResponseMessage("VDFResponse");
            response->setVehicleId(vehicleId.c_str());
            response->setFogId(currentFogId.c_str());
            response->setChallengeHash(challengeHash.c_str());
            response->setResponse(vdfResult);
            response->setResponseTime(responseTime);
            response->setPosX(pos.x);
            response->setPosY(pos.y);
            response->setSpeed(speed);
            response->setTimestamp(simTime());
            response->setIsEncrypted(false);

            // Encrypt before sending
            response->setIsEncrypted(true);

            EV_INFO << "[VehicleApp] " << vehicleId
                    << " solved VDF. Result=" << vdfResult
                    << " ResponseTime=" << responseTime
                    << " Pos=(" << pos.x << "," << pos.y << ")"
                    << " Speed=" << speed << std::endl;

            sendToRSU(response);

            puzzlesSolved++;
            puzzleReceived = false;
        }
    }
    else {
        veins::DemoBaseApplLayer::handleSelfMsg(msg);
    }
}

void VehicleApp::onWSM(veins::BaseFrame1609_4* frame)
{
    messagesReceived++;

    // Try to extract ChallengeMessage
    ChallengeMessage* challenge = dynamic_cast<ChallengeMessage*>(frame->getEncapsulatedPacket());
    if (challenge) {
        // Decrypt the challenge (abstraction)
        decryptReceived(challenge);

        EV_INFO << "[VehicleApp] " << vehicleId
                << " received challenge from Fog: " << challenge->getFogId()
                << " Nonce: " << challenge->getNonce()
                << " t: " << challenge->getDelayParameter() << std::endl;

        // Store challenge parameters
        currentFogId = challenge->getFogId();
        currentNonce = challenge->getNonce();
        delayParameter = challenge->getDelayParameter();
        challengeTimestamp = challenge->getTimestamp();
        puzzleReceived = true;

        // Schedule VDF computation with small delay to simulate processing
        if (vdfSolveTimer->isScheduled()) {
            cancelEvent(vdfSolveTimer);
        }
        scheduleAt(simTime() + uniform(0.01, 0.1), vdfSolveTimer);
        return;
    }

    // Try to extract ClassificationMessage
    ClassificationMessage* classification = dynamic_cast<ClassificationMessage*>(frame->getEncapsulatedPacket());
    if (classification) {
        decryptReceived(classification);

        EV_INFO << "[VehicleApp] " << vehicleId
                << " received classification: " << classification->getClassification()
                << " SuspicionScore: " << classification->getSuspicionScore() << std::endl;
        return;
    }
}

void VehicleApp::onWSA(veins::DemoServiceAdvertisment* wsa)
{
    // Not used in this application
}

void VehicleApp::handlePositionUpdate(cObject* obj)
{
    veins::DemoBaseApplLayer::handlePositionUpdate(obj);

    if (mobility) {
        veins::Coord currentPos = mobility->getPositionAt(simTime());

        // Update last known position for spatial tracking
        lastPosition = currentPos;
        lastPositionTime = simTime();
    }
}

// ========== RSA Abstraction Layer ==========

void VehicleApp::encryptAndSend(cPacket* pkt, const char* gateName)
{
    // RSA abstraction: simulate encryption without actual crypto
    // In production, encrypt with recipient's public key
    EV_INFO << "[VehicleApp] " << vehicleId
            << " encrypting packet: " << pkt->getName() << std::endl;

    // Mark as encrypted (abstraction)
    VDFResponseMessage* vdfResp = dynamic_cast<VDFResponseMessage*>(pkt);
    if (vdfResp) {
        vdfResp->setIsEncrypted(true);
    }
    VehicleBeacon* beacon = dynamic_cast<VehicleBeacon*>(pkt);
    if (beacon) {
        beacon->setIsEncrypted(true);
    }
}

void VehicleApp::decryptReceived(cPacket* pkt)
{
    // RSA abstraction: simulate decryption without actual crypto
    // In production, decrypt with vehicle's private key
    EV_INFO << "[VehicleApp] " << vehicleId
            << " decrypting packet: " << pkt->getName() << std::endl;

    ChallengeMessage* challenge = dynamic_cast<ChallengeMessage*>(pkt);
    if (challenge) {
        challenge->setIsEncrypted(false);
    }
    ClassificationMessage* classification = dynamic_cast<ClassificationMessage*>(pkt);
    if (classification) {
        classification->setIsEncrypted(false);
    }
}

// ========== VDF Computation ==========

std::string VehicleApp::computeSHA256(const std::string& input)
{
    // Simplified deterministic hash for simulation
    // Produces a hex string from input using DJB2 hash algorithm variant
    // In production, replace with OpenSSL SHA-256
    unsigned long hash = 5381;
    for (char c : input) {
        hash = ((hash << 5) + hash) + static_cast<unsigned char>(c);
    }
    std::stringstream ss;
    ss << std::hex << (hash % 1000000007UL);
    return ss.str();
}

long VehicleApp::computeVDF(const std::string& challengeHash, int t, int N)
{
    // Convert hex hash string to integer mod N
    long x = 0;
    for (char c : challengeHash) {
        if (c >= '0' && c <= '9') {
            x = (x * 16 + (c - '0')) % N;
        } else if (c >= 'a' && c <= 'f') {
            x = (x * 16 + (c - 'a' + 10)) % N;
        } else if (c >= 'A' && c <= 'F') {
            x = (x * 16 + (c - 'A' + 10)) % N;
        }
    }

    // Ensure x is positive and non-zero
    if (x <= 0) x = 1;

    // Compute y = x^t mod N (sequential exponentiation)
    long y = x;
    for (int i = 1; i < t; i++) {
        y = (y * x) % N;
    }

    return y;
}

// ========== Communication ==========

void VehicleApp::sendToRSU(cPacket* pkt)
{
    // Send packet directly to RSU module using sendDirect
    cModule* network = getParentModule()->getParentModule();
    cModule* rsuModule = network->getSubmodule("rsu");

    if (rsuModule) {
        // Use sendDirect to RSU's handleMessage
        sendDirect(pkt, rsuModule, "fogIn");

        EV_INFO << "[VehicleApp] " << vehicleId
                << " sent packet to RSU via sendDirect" << std::endl;
    } else {
        EV_ERROR << "[VehicleApp] " << vehicleId
                 << " ERROR: Could not find RSU module!" << std::endl;
        delete pkt;
    }
}

} // namespace vanet
