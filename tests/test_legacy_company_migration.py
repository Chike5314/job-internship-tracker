"""Legacy company migration checks using an isolated moto AWS world."""

import boto3
import pytest
from moto import mock_aws

from common import dynamo, team
from conftest import call
from scripts.migrate_legacy_companies import MigrationError, main, migrate


def _create_user(idp, pool_id, email):
    response = idp.admin_create_user(
        UserPoolId=pool_id,
        Username=email,
        MessageAction="SUPPRESS",
        UserAttributes=[
            {"Name": "email", "Value": email},
            {"Name": "email_verified", "Value": "true"},
        ],
    )
    return {
        "username": response["User"]["Username"],
        "userId": next(
            item["Value"]
            for item in response["User"]["Attributes"]
            if item["Name"] == "sub"
        ),
    }


@pytest.fixture
def migration_world():
    from conftest import _clear_cached_clients

    with mock_aws():
        _clear_cached_clients()
        _create_migration_tables()
        idp = boto3.client("cognito-idp", region_name="us-east-1")
        pool_id = idp.create_user_pool(PoolName="migration-test-pool")["UserPool"]["Id"]
        for group in ("Recruiters", "Companies"):
            idp.create_group(UserPoolId=pool_id, GroupName=group)

        companies = []
        owner_users = []
        statuses = ("VERIFIED", "PENDING_VERIFICATION", "REJECTED")
        for index, status in enumerate(statuses, 1):
            user = _create_user(idp, pool_id, f"legacy-{index}@example.com")
            idp.admin_add_user_to_group(
                UserPoolId=pool_id,
                Username=user["username"],
                GroupName="Recruiters",
            )
            if index == 1:
                idp.admin_add_user_to_group(
                    UserPoolId=pool_id,
                    Username=user["username"],
                    GroupName="Companies",
                )
            company_id = user["userId"]
            item = {
                "companyId": company_id,
                "companyName": f"Legacy Company {index}",
                "contactEmail": f"legacy-{index}@example.com",
                "companyWebsiteUrl": f"https://legacy-{index}.example.com",
                "verificationStatus": status,
                "createdAt": f"2026-10-{index + 10:02d}T12:00:00Z",
            }
            dynamo.companies().put_item(Item=item)
            companies.append(item)
            owner_users.append(user)

        existing_owner = owner_users[0]
        team.ensure_member(
            existing_owner["userId"],
            existing_owner["userId"],
            role=team.OWNER,
            invited_email="legacy-1@example.com",
            invited_by=existing_owner["userId"],
        )

        current_owner = _create_user(idp, pool_id, "current@example.com")
        idp.admin_add_user_to_group(
            UserPoolId=pool_id,
            Username=current_owner["username"],
            GroupName="Recruiters",
        )
        current_company = {
            "companyId": "current-company-id",
            "companyName": "Current Company",
            "contactEmail": "current@example.com",
            "companyWebsiteUrl": "https://current.example.com",
            "verificationStatus": "VERIFIED",
            "createdAt": "2026-12-01T12:00:00Z",
        }
        dynamo.companies().put_item(Item=current_company)
        team.ensure_member(
            current_company["companyId"],
            current_owner["userId"],
            role=team.OWNER,
            invited_email="current@example.com",
            invited_by=current_owner["userId"],
        )
        companies.append(current_company)

        teammate = _create_user(idp, pool_id, "teammate@example.com")
        idp.admin_add_user_to_group(
            UserPoolId=pool_id,
            Username=teammate["username"],
            GroupName="Recruiters",
        )
        team.ensure_member(
            current_company["companyId"],
            teammate["userId"],
            role=team.RECRUITER,
            invited_email="teammate@example.com",
            invited_by=current_owner["userId"],
        )

        postings = []
        applications = []
        for index, company in enumerate(companies, 1):
            count = 2 if index == 1 else 1
            for offset in range(count):
                job_id = f"job-{index}-{offset + 1}"
                posting = {
                    "jobId": job_id,
                    "companyId": company["companyId"],
                    "title": f"Posting {job_id}",
                    "postingStatus": "PUBLISHED",
                    "createdAt": f"2026-12-02T0{index}:00:00Z",
                }
                dynamo.jobs().put_item(Item=posting)
                postings.append(posting)
                application_id = f"application-{job_id}"
                application = {
                    "applicationId": application_id,
                    "applicantId": f"applicant-{index}",
                    "jobId": job_id,
                    "companyId": company["companyId"],
                    "status": "SUBMITTED",
                    "appliedAt": f"2026-12-02T0{index}:10:00Z",
                }
                dynamo.applications().put_item(Item=application)
                applications.append(application)
                dynamo.users().put_item(
                    Item={
                        "userId": application["applicantId"],
                        "fullName": f"Applicant {index}",
                        "email": f"applicant-{index}@example.com",
                    }
                )
        yield {
            "poolId": pool_id,
            "idp": idp,
            "companies": companies,
            "owners": owner_users,
            "postings": postings,
            "applications": applications,
            "teammate": teammate,
        }
        _clear_cached_clients()


def _create_migration_tables():
    client = boto3.client("dynamodb", region_name="us-east-1")
    on_demand = {"BillingMode": "PAY_PER_REQUEST"}

    def create_table(name, key_schema, attributes, indexes=None):
        args = {
            "TableName": name,
            "KeySchema": key_schema,
            "AttributeDefinitions": attributes,
            **on_demand,
        }
        if indexes:
            args["GlobalSecondaryIndexes"] = indexes
        client.create_table(**args)

    def attr(name):
        return {"AttributeName": name, "AttributeType": "S"}

    def gsi(name, hash_key, range_key):
        return {
            "IndexName": name,
            "KeySchema": [
                {"AttributeName": hash_key, "KeyType": "HASH"},
                {"AttributeName": range_key, "KeyType": "RANGE"},
            ],
            "Projection": {"ProjectionType": "ALL"},
        }

    status_attributes = [attr("verificationStatus"), attr("createdAt")]
    create_table(
        "test-companies",
        [{"AttributeName": "companyId", "KeyType": "HASH"}],
        [attr("companyId"), *status_attributes],
        [gsi("VerificationStatusIndex", "verificationStatus", "createdAt")],
    )
    create_table(
        "test-organisations",
        [{"AttributeName": "organisationId", "KeyType": "HASH"}],
        [attr("organisationId"), *status_attributes],
        [gsi("VerificationStatusIndex", "verificationStatus", "createdAt")],
    )
    create_table(
        "test-members",
        [
            {"AttributeName": "companyId", "KeyType": "HASH"},
            {"AttributeName": "userId", "KeyType": "RANGE"},
        ],
        [attr("companyId"), attr("userId")],
        [gsi("UserMembershipIndex", "userId", "companyId")],
    )
    create_table(
        "test-jobs",
        [{"AttributeName": "jobId", "KeyType": "HASH"}],
        [attr("jobId"), attr("companyId")],
        [gsi("CompanyIndex", "companyId", "jobId")],
    )
    create_table(
        "test-applications",
        [{"AttributeName": "applicationId", "KeyType": "HASH"}],
        [attr("applicationId")],
    )
    create_table(
        "test-users",
        [{"AttributeName": "userId", "KeyType": "HASH"}],
        [attr("userId")],
    )


def _migrate(world, *, dry_run, **kwargs):
    return migrate(
        companies_table=dynamo.companies(),
        organisations_table=dynamo.organisations(),
        members_table=dynamo.members(),
        jobs_table=dynamo.jobs(),
        applications_table=dynamo.applications(),
        dynamodb_client=boto3.client("dynamodb", region_name="us-east-1"),
        cognito_client=world["idp"],
        user_pool_id=world["poolId"],
        dry_run=dry_run,
        run_id="migration-test-run",
        migrated_at="2026-12-03T10:00:00+00:00",
        **kwargs,
    )


def _group_names(world, username):
    return {
        item["GroupName"]
        for item in world["idp"].admin_list_groups_for_user(
            UserPoolId=world["poolId"], Username=username
        )["Groups"]
    }


def test_dry_run_reports_full_plan_without_writing(migration_world):
    world = migration_world
    before_members = dynamo.members().scan()["Items"]
    report = _migrate(world, dry_run=True)

    assert report["status"] == "READY"
    assert report["counts"] == {
        "v1CompaniesFound": 3,
        "organisationsCreated": 4,
        "organisationsMatched": 0,
        "ownersAssigned": 3,
        "ownersCreated": 2,
        "ownersMatched": 1,
        "recruitersToCompaniesGroupUpdates": 5,
        "postingsPreserved": 5,
        "applicationsPreserved": 5,
    }
    assert len(report["ids"]["postingIds"]) == 5
    assert len(report["ids"]["applicationIds"]) == 5
    assert report["before"]["counts"]["companies"] == 4
    assert report["before"]["counts"]["activeOwnerMemberships"] == 2
    assert report["before"]["relationships"]["postingsByCompany"]
    assert report["before"]["relationships"]["applicationsByPosting"]
    assert report["after"]["counts"]["organisations"] == 4
    assert report["after"]["counts"]["recruitersGroupUsers"] == 0
    assert report["before"]["counts"]["companiesGroupUsers"] == 1
    assert report["after"]["counts"]["companiesGroupUsers"] == 5
    assert report["after"]["counts"]["activeOwnerMemberships"] == 4
    assert set(report["after"]["ids"]["organisationIds"]) == set(
        report["before"]["ids"]["companyIds"]
    )
    assert dynamo.organisations().scan()["Items"] == []
    assert dynamo.members().scan()["Items"] == before_members
    for index, user in enumerate(world["owners"]):
        assert "Recruiters" in _group_names(world, user["username"])
        assert ("Companies" in _group_names(world, user["username"])) == (index == 0)


def test_cli_dry_run_uses_only_isolated_moto_resources(migration_world, capsys):
    world = migration_world
    result = main([
        "--region", "us-east-1",
        "--user-pool-id", world["poolId"],
        "--companies-table", "test-companies",
        "--organisations-table", "test-organisations",
        "--members-table", "test-members",
        "--jobs-table", "test-jobs",
        "--applications-table", "test-applications",
        "--v1-cutoff", "2026-11-17T00:00:00Z",
        "--dry-run",
    ])
    output = capsys.readouterr().out
    assert result == 0
    assert '"status": "READY"' in output
    assert '"activeOwnerMemberships": 2' in output
    assert '"activeOwnerMemberships": 4' in output
    assert dynamo.organisations().scan()["Items"] == []


def test_apply_preserves_ids_statuses_and_relationships_and_is_idempotent(migration_world):
    world = migration_world
    before_postings = {item["jobId"]: item for item in world["postings"]}
    before_applications = {
        item["applicationId"]: item for item in world["applications"]
    }

    report = _migrate(world, dry_run=False)

    assert report["status"] == "COMMITTED"
    assert report["after"]["counts"]["postings"] == 5
    assert report["after"]["counts"]["applications"] == 5
    assert report["after"]["ids"]["applicationIds"] == report["before"]["ids"][
        "applicationIds"
    ]
    organisations = dynamo.organisations().scan()["Items"]
    assert {
        item["organisationId"] for item in organisations
    } == {item["companyId"] for item in world["companies"]}
    for company in world["companies"]:
        organisation = dynamo.organisations().get_item(
            Key={"organisationId": company["companyId"]}
        )["Item"]
        assert organisation["companyId"] == company["companyId"]
        assert organisation["verificationStatus"] == company["verificationStatus"]
        if company["createdAt"] < "2026-11-17T00:00:00Z":
            assert organisation["firstOwnerUserId"] == company["companyId"]
            membership = team.get_membership(
                company["companyId"], company["companyId"]
            )
            assert membership["role"] == "OWNER"

    assert {item["jobId"]: item for item in dynamo.jobs().scan()["Items"]} == before_postings
    assert {
        item["applicationId"]: item
        for item in dynamo.applications().scan()["Items"]
    } == before_applications
    for application in before_applications.values():
        assert application["companyId"] == before_postings[application["jobId"]]["companyId"]

    for user in world["owners"]:
        assert "Companies" in _group_names(world, user["username"])
        assert "Recruiters" not in _group_names(world, user["username"])
    assert "Companies" in _group_names(world, world["teammate"]["username"])
    assert "Recruiters" not in _group_names(world, world["teammate"]["username"])

    company_handler = __import__(
        "handlers.company_service.handler", fromlist=["lambda_handler"]
    ).lambda_handler
    owner_id = world["owners"][0]["userId"]
    status, mine = call(
        company_handler,
        "GET",
        "/companies/mine",
        user=owner_id,
        groups=("Companies",),
    )
    assert status == 200
    assert mine["company"]["companyId"] == owner_id
    jobs_handler = __import__(
        "handlers.jobs_service.handler", fromlist=["lambda_handler"]
    ).lambda_handler
    status, mine_jobs = call(
        jobs_handler,
        "GET",
        "/jobs/mine",
        user=owner_id,
        groups=("Companies",),
    )
    assert status == 200
    assert {job["companyId"] for job in mine_jobs["jobs"]} == {owner_id}
    application_handler = __import__(
        "handlers.application_service.handler", fromlist=["lambda_handler"]
    ).lambda_handler
    status, application_detail = call(
        application_handler,
        "GET",
        "/applications/{id}",
        user=owner_id,
        groups=("Companies",),
        path={"id": world["applications"][0]["applicationId"]},
    )
    assert status == 200, application_detail
    assert (
        application_detail["application"]["companyName"]
        == "Legacy Company 1"
    )

    second = _migrate(world, dry_run=False)
    assert second["status"] == "COMMITTED"
    assert second["counts"]["organisationsCreated"] == 0
    assert second["counts"]["ownersCreated"] == 0
    assert second["counts"]["recruitersToCompaniesGroupUpdates"] == 0


def test_preflight_mismatch_blocks_all_writes(migration_world):
    world = migration_world
    dynamo.organisations().put_item(
        Item={
            "organisationId": world["companies"][0]["companyId"],
            "companyId": world["companies"][0]["companyId"],
            "companyName": "Conflicting name",
        }
    )

    report = _migrate(world, dry_run=False)

    assert report["status"] == "BLOCKED"
    assert any("conflicts" in issue for issue in report["issues"])
    assert dynamo.organisations().scan()["Items"][0]["companyName"] == "Conflicting name"
    assert len(dynamo.members().scan()["Items"]) == 3
    assert all(
        "Recruiters" in _group_names(world, user["username"])
        for user in world["owners"]
    )


def test_group_failure_rolls_back_organisation_owner_and_group_changes(
    migration_world, monkeypatch
):
    world = migration_world
    idp = world["idp"]
    original_remove = idp.admin_remove_user_from_group
    failed_once = {"value": False}

    def remove_then_fail_once(**kwargs):
        original_remove(**kwargs)
        if not failed_once["value"]:
            failed_once["value"] = True
            raise RuntimeError("simulated Cognito response failure")

    monkeypatch.setattr(idp, "admin_remove_user_from_group", remove_then_fail_once)

    with pytest.raises(MigrationError, match="rollback was attempted"):
        _migrate(world, dry_run=False)

    assert dynamo.organisations().scan()["Items"] == []
    assert len(dynamo.members().scan()["Items"]) == 3
    for index, user in enumerate(world["owners"]):
        assert "Recruiters" in _group_names(world, user["username"])
        assert ("Companies" in _group_names(world, user["username"])) == (index == 0)
