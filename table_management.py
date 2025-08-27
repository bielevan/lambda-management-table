import boto3
import logging
import awswrangler as wr
from typing import Dict
from clients import AWSClientFactory


logger = logging.getLogger(__name__)


class ManagementTable:
    """Class to manage AWS Glue table

    Args:
        config (Dict[str, any]): Configuration dictionary with keys:
            - table_name (str): Name of the table.
            - database_name (str): Name of the database.
        
    Methods:
        drop_partitions(partitions: list, drop_files: bool) -> None:
            Drop specified partitions from the table.

    """

    _table_name: str = None
    _database_name: str = None
    _config: Dict[str, any] = None
    _table_description: Dict[str, any] = None


    def __init__(self, config: Dict[str, any]):
        self._config = config
        self._table_name = config["table_name"]
        self._database_name = config["database_name"]
        self._table_description = self.__get_table()
        logger.info("ManagementTable initialized for table: %s", self._table_name)


    def __get_table(self) -> Dict[str, any]:
        """Retrieve table details from AWS Glue Catalog

        Returns:
            Dict[str, any]: Table details.
        """
        glue_client = AWSClientFactory.get_glue_client()

        try:
            # Get table details
            response = glue_client.get_table(
                DatabaseName=self._database_name, 
                Name=self._table_name
            )
            table_data = response["Table"]

            # Extract table information
            table_name = table_data["Name"]
            database_name = table_data["DatabaseName"]
            location = table_data["StorageDescriptor"]["Location"]
            partitions = []

            # Get partition keys
            if "PartitionKeys" in table_data:
                for partition in table_data["PartitionKeys"]:
                    partitions.append({
                        "Name": partition["Name"],
                        "Type": partition["Type"]
                    })

            return {
                "table": table_name,
                "database": database_name,
                "location": location,
                "partitions": partitions
            }

        except Exception as e:
            raise RuntimeError(f"Error retrieving table details: {str(e)}")


    def __drop_partitions(self) -> None:
        """
        Drop a partition from the AWS Glue table.

        The partition values are retrieved from self._config["partitions_value"].
        Validates the partition values and types before attempting to drop the partition.

        Raises:
            ValueError: If the number of partition values does not match the number of partition keys.
            TypeError: If a partition value cannot be converted to the required type.
            RuntimeError: If an error occurs while dropping the partition.
        """
        glue_client = AWSClientFactory.get_glue_client()

        # Retrieve partition keys and values
        partition_keys = self._table_description["partitions"]
        partition_values = self._config.get("partitions_value", [])

        # Validate the number of partition values
        if len(partition_keys) != len(partition_values):
            raise ValueError(
                f"Mismatch between partition keys ({len(partition_keys)}) and values ({len(partition_values)})."
            )

        # Convert partition values to the correct types
        converted_values = []
        for i, key in enumerate(partition_keys):
            partition_name = key["Name"]
            partition_type = key["Type"]
            value = partition_values[i]

            try:
                if partition_type == "string":
                    converted_values.append(value)
                elif partition_type == "int":
                    converted_values.append(int(value))
                elif partition_type == "float":
                    converted_values.append(float(value))
                else:
                    raise TypeError(f"Unsupported partition type: {partition_type}")
            except ValueError:
                raise TypeError(
                    f"Invalid value for partition '{partition_name}' of type '{partition_type}': {value}"
                )

        # Attempt to drop the partition
        try:
            glue_client.delete_partition(
                DatabaseName=self._table_description["database"],
                TableName=self._table_description["table"],
                PartitionValues=converted_values,
            )
            logger.info(
                "Successfully dropped partition with values: %s", converted_values
            )
        except Exception as e:
            raise RuntimeError(
                f"Error dropping partition with values {converted_values}: {str(e)}"
            )


    def __update_partitions(self) -> None:
        """
        Execute MSCK REPAIR TABLE on the table to update all partitions using awswrangler.

        This function ensures that the table's metadata is synchronized with the underlying data.

        Raises:
            RuntimeError: If an error occurs while repairing the table.
        """
        try:
            database_name = self._table_description["database"]
            table_name = self._table_description["table"]

            # Execute MSCK REPAIR TABLE using awswrangler
            wr.catalog.msck_repair_table(database=database_name, table=table_name)
            logger.info("Successfully repaired table partitions for table: %s", table_name)

        except Exception as e:
            raise RuntimeError(f"Error repairing table partitions: {str(e)}")


    def __delete_files_partition(self) -> None:
        pass