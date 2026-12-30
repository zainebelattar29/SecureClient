
import os
import json
import urllib.request

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

from .db import get_db_connection

load_dotenv()

app = Flask(__name__)
csrf = CSRFProtect(app)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

if not app.secret_key or not ADMIN_USERNAME or not ADMIN_PASSWORD:
    raise RuntimeError("Configuration manquante dans .env")

ADMIN_PASSWORD_HASH = generate_password_hash(ADMIN_PASSWORD)


def login_required():
    return "username" in session


@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if (
            username == ADMIN_USERNAME
            and check_password_hash(ADMIN_PASSWORD_HASH, password)
        ):
            session.clear()
            session["username"] = username

            return redirect(url_for("dashboard"))

        flash("Identifiants incorrects.")

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if not login_required():
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        username=session["username"]
    )


@app.route("/clients")
def clients():

    if not login_required():
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM clients ORDER BY id DESC")
        clients_list = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "clients.html",
        clients=clients_list
    )


@app.route("/clients/add", methods=["POST"])
def add_client():

    if not login_required():
        return redirect(url_for("login"))

    nom = request.form.get("nom", "").strip()
    prenom = request.form.get("prenom", "").strip()
    email = request.form.get("email", "").strip()
    telephone = request.form.get("telephone", "").strip()

    if not nom or not prenom or not email:
        flash("Veuillez remplir les champs obligatoires.")
        return redirect(url_for("clients"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO clients (nom, prenom, email, telephone)
            VALUES (%s, %s, %s, %s)
            """,
            (nom, prenom, email, telephone or None)
        )

        connection.commit()
        flash("Client ajoutÃƒÂ© avec succÃƒÂ¨s !")

    except Exception:
        connection.rollback()
        flash("Impossible d'ajouter ce client. VÃƒÂ©rifiez les informations.")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("clients"))


@app.route("/clients/edit/<int:client_id>", methods=["GET", "POST"])
def edit_client(client_id):

    if not login_required():
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM clients WHERE id = %s",
            (client_id,)
        )
        client = cursor.fetchone()

        if client is None:
            flash("Client introuvable.")
            return redirect(url_for("clients"))

        if request.method == "POST":

            nom = request.form.get("nom", "").strip()
            prenom = request.form.get("prenom", "").strip()
            email = request.form.get("email", "").strip()
            telephone = request.form.get("telephone", "").strip()

            if not nom or not prenom or not email:
                flash("Veuillez remplir les champs obligatoires.")
                return render_template(
                    "edit_client.html",
                    client=client
                )

            cursor.execute(
                """
                UPDATE clients
                SET nom = %s, prenom = %s, email = %s, telephone = %s
                WHERE id = %s
                """,
                (nom, prenom, email, telephone or None, client_id)
            )

            connection.commit()
            flash("Client modifiÃƒÂ© avec succÃƒÂ¨s !")

            return redirect(url_for("clients"))

    except Exception:
        connection.rollback()
        flash("Impossible de modifier ce client.")

        return redirect(url_for("clients"))

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "edit_client.html",
        client=client
    )


@app.route("/clients/delete/<int:client_id>", methods=["POST"])
def delete_client(client_id):

    if not login_required():
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM clients WHERE id = %s",
            (client_id,)
        )

        connection.commit()
        flash("Client supprimÃƒÂ© avec succÃƒÂ¨s !")

    except Exception:
        connection.rollback()
        flash("Impossible de supprimer ce client.")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("clients"))


@app.route("/infrastructure")
def infrastructure():

    if not login_required():
        return redirect(url_for("login"))

    snapshot_path = "/app/data/docker-stats.json"
    snapshot = {"generated_at": None, "containers": []}
    error = None

    try:
        with open(snapshot_path, "r", encoding="utf-8") as file:
            snapshot = json.load(file)

        if (
            not isinstance(snapshot, dict)
            or not isinstance(snapshot.get("containers"), list)
        ):
            raise ValueError("Format JSON invalide.")

    except FileNotFoundError:
        error = "Fichier de monitoring introuvable."
    except (OSError, json.JSONDecodeError, ValueError):
        error = "Impossible de lire les donnÃƒÂ©es Docker."

    containers = snapshot.get("containers", [])
    running_count = sum(
        1 for c in containers if c.get("state") == "running"
    )
    stopped_count = sum(
        1 for c in containers if c.get("state") != "running"
    )

    return render_template(
        "infrastructure.html",
        username=session["username"],
        containers=containers,
        running_count=running_count,
        stopped_count=stopped_count,
        generated_at=snapshot.get("generated_at"),
        error=error
    )

@app.route("/deployments")
def deployments():

    if not login_required():
        return redirect(url_for("login"))

    # Vérification de Vault
    vault_status = "Indisponible"
    vault_addr = os.environ.get(
        "VAULT_ADDR",
        "http://secureclient-vault:8200"
    ).rstrip("/")

    try:
        with urllib.request.urlopen(
            f"{vault_addr}/v1/sys/health",
            timeout=3
        ) as response:
            if response.status == 200:
                vault_status = "Opérationnel"
            else:
                vault_status = "À vérifier"
    except Exception:
        vault_status = "Indisponible"

    # Vérification de MySQL via la configuration Vault
    db_status = "Indisponible"
    connection = None

    try:
        connection = get_db_connection()
        connection.ping(reconnect=False, attempts=1, delay=0)
        db_status = "Connecté"
    except Exception:
        db_status = "Indisponible"
    finally:
        if connection is not None:
            connection.close()

    return render_template(
        "deployments.html",
        username=session["username"],
        app_status="Opérationnel",
        db_status=db_status,
        vault_status=vault_status
    )
@app.route("/monitoring")
def monitoring():

    if not login_required():
        return redirect(url_for("login"))

    snapshot_path = "/app/data/docker-stats.json"
    snapshot = {"generated_at": None, "containers": []}
    error = None

    try:
        with open(snapshot_path, "r", encoding="utf-8") as file:
            snapshot = json.load(file)

        if not isinstance(snapshot, dict) or not isinstance(snapshot.get("containers"), list):
            raise ValueError("Format JSON invalide.")

    except FileNotFoundError:
        error = "Fichier de monitoring introuvable."
    except (OSError, json.JSONDecodeError, ValueError):
        error = "Impossible de lire les données Docker."

    containers = []
    cpu_values = []
    memory_values = []
    alerts = []

    for item in snapshot.get("containers", []):
        if not isinstance(item, dict):
            continue

        container = dict(item)

        try:
            cpu_value = float(str(item.get("cpu", "")).replace("%", "").strip())
            cpu_value = max(0, min(cpu_value, 100))
        except (ValueError, TypeError):
            cpu_value = None

        try:
            memory_value = float(str(item.get("memory_pct", "")).replace("%", "").strip())
            memory_value = max(0, min(memory_value, 100))
        except (ValueError, TypeError):
            memory_value = None

        container["cpu_value"] = cpu_value
        container["memory_value"] = memory_value

        if item.get("state") == "running":
            if cpu_value is not None:
                cpu_values.append(cpu_value)
            if memory_value is not None:
                memory_values.append(memory_value)
        else:
            alerts.append({
                "name": item.get("name", "Container inconnu"),
                "status": item.get("status", "Arrêté")
            })

        containers.append(container)

    running_count = sum(1 for item in containers if item.get("state") == "running")
    stopped_count = len(containers) - running_count
    avg_cpu = round(sum(cpu_values) / len(cpu_values), 2) if cpu_values else 0
    avg_memory = round(sum(memory_values) / len(memory_values), 2) if memory_values else 0

    return render_template(
        "monitoring.html",
        username=session["username"],
        containers=containers,
        running_count=running_count,
        stopped_count=stopped_count,
        avg_cpu=avg_cpu,
        avg_memory=avg_memory,
        alerts=alerts,
        generated_at=snapshot.get("generated_at"),
        error=error
    )


@app.route("/security")
def security():

    if not login_required():
        return redirect(url_for("login"))

    report_path = "/app/data/trivy-report.json"
    report = None
    scan_error = None

    try:
        with open(report_path, "r", encoding="utf-8") as file:
            report = json.load(file)

        if not isinstance(report, dict):
            raise ValueError("Format JSON invalide.")

    except FileNotFoundError:
        scan_error = "Rapport Trivy introuvable."
    except (OSError, json.JSONDecodeError, ValueError):
        scan_error = "Impossible de lire le rapport Trivy."

    severity_counts = {
        "CRITICAL": 0,
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0,
        "UNKNOWN": 0
    }

    source_counts = []
    top_vulnerabilities = []
    total_vulnerabilities = 0
    total_packages = 0

    if report:
        for result in report.get("Results", []):
            vulnerabilities = result.get("Vulnerabilities") or []
            packages = result.get("Packages") or []

            total_packages += len(packages)
            total_vulnerabilities += len(vulnerabilities)

            for vulnerability in vulnerabilities:
                severity = (
                    vulnerability.get("Severity") or "UNKNOWN"
                ).upper()

                if severity not in severity_counts:
                    severity = "UNKNOWN"

                severity_counts[severity] += 1

                top_vulnerabilities.append({
                    "id": vulnerability.get("VulnerabilityID", "N/A"),
                    "package": vulnerability.get("PkgName", "N/A"),
                    "installed_version": vulnerability.get("InstalledVersion", "N/A"),
                    "fixed_version": vulnerability.get("FixedVersion") or "Non disponible",
                    "severity": severity,
                    "title": vulnerability.get("Title", "Aucune description"),
                    "url": vulnerability.get("PrimaryURL", "")
                })

            source_counts.append({
                "target": result.get("Target", "Unknown"),
                "type": result.get("Type", "Unknown"),
                "count": len(vulnerabilities),
                "packages": len(packages)
            })

    severity_order = {
        "CRITICAL": 0,
        "HIGH": 1,
        "MEDIUM": 2,
        "LOW": 3,
        "UNKNOWN": 4
    }

    top_vulnerabilities.sort(
        key=lambda item: severity_order.get(item["severity"], 99)
    )
    top_vulnerabilities = top_vulnerabilities[:15]

    return render_template(
        "security.html",
        username=session["username"],
        severity_counts=severity_counts,
        source_counts=source_counts,
        top_vulnerabilities=top_vulnerabilities,
        total_vulnerabilities=total_vulnerabilities,
        total_packages=total_packages,
        scan_error=scan_error,
        scan_date=(
            os.path.getmtime(report_path)
            if os.path.exists(report_path)
            else None
        )
    )


@app.route("/backup")
def backup():

    if not login_required():
        return redirect(url_for("login"))

    status_path = "/app/data/backup-status.json"
    backup_status = {
        "generated_at": None,
        "backup_count": 0,
        "restore_test": "NOT_TESTED",
        "restored_database": None,
        "restored_records": 0,
        "backups": []
    }
    backup_error = None

    try:
        with open(status_path, "r", encoding="utf-8-sig") as file:
            backup_status = json.load(file)

        if (
            not isinstance(backup_status, dict)
            or not isinstance(backup_status.get("backups"), list)
        ):
            raise ValueError("Format JSON invalide.")

    except FileNotFoundError:
        backup_error = "Fichier de sauvegarde introuvable."
    except (OSError, json.JSONDecodeError, ValueError):
        backup_error = "Impossible de lire les informations de sauvegarde."

    backups = backup_status.get("backups", [])

    return render_template(
        "backup.html",
        username=session["username"],
        backup_status=backup_status,
        backups=backups,
        backup_error=backup_error
    )

@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)


